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
 * موجة BS — أندرويد وتصميم: ميزانية أدوات رسم زيتي بحصة
 * وتراكمي وهدف صفحات قراءة رواية ومؤشر تركيز برمجة
 * صباحي وساعات قراءة وكتابة (Canvas)، منتقيات عرض لوحة
 * محتوى جانبية واستدارة بطاقة محتوى وحشوة بطاقة محتوى
 * وحجم أيقونة بطاقة، حقلا رمز ورشة نجارة شكلي وطول رف
 * أحذية يدوي، وبطاقات ولوحات زجاجية (خط عربي/حقيبة
 * رحلة بحرية/مسرح صغير/أدراج أدوات خياطة/فخار/ألوان
 * مائية/جيتار كلاسيك/حفظ قصائد/منطاد/عملات قديمة/
 * بلياردو/عدة رسم ميداني/تنس طاولة/مكيفات منزلية).
 * نفس دلالات wave_bs_android.py.
 * حدود: البيانات المعطاة حالة وردود، مش حصص ولا تأجير
 * ولا حجز ولا فحص حقيقي؛ مؤشر التركيز وساعات القراءة
 * والكتابة أرقام معطاة مش قياس تركيز فعلي ولا تتبع
 * قراءة؛ المنتقيات قيم dp معلنة، ورمز ورشة النجارة
 * ABC123 تنسيق شكلي مش عضوية، وطول رف الأحذية يدوي
 * ومرجع 140 سم معلن للمقارنة؛ الزجاج تدرج شفاف بلمعة
 * وحدود، والضبابية الحقيقية في زجاج_سائل API 31+.
 * لم يتم اختبار هذه الموجة على هاتف Galaxy A72 الحقيقي.
 */
public final class SahlWaveBS {
    private SahlWaveBS() {}

    private static final int[] PALETTE = {
        0xFF33566B, 0xFFB07A4F, 0xFF5E7A61,
        0xFF7A6A53, 0xFF3E6B7A, 0xFF6E8B67,
        0xFF9A6A4A, 0xFF546E7A};
    private static final String[][] SIDE_CONTENT_PANEL_WIDTHS = {
        {"مدمجة", "280"}, {"متوازنة", "320"}, {"مريحة", "360"}, {"واسعة", "400"}};
    private static final String[][] CONTENT_CARD_RADII = {
        {"هادئة", "12"}, {"متوازنة", "18"}, {"مستديرة", "24"}, {"دائرية", "30"}};
    private static final String[][] CONTENT_CARD_PADDINGS = {
        {"مدمجة", "12"}, {"متوازنة", "16"}, {"مريحة", "20"}, {"واسعة", "24"}};
    private static final String[][] CARD_ICON_SIZES = {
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
            if (kind.equals(m.get("__uiBS"))) return m;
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
        m.put("__uiBS", kind);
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
    public static Object oilPaintBudgetTotal(Object items) {
        double total = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"مبلغ", "amount", "0"}}))
            total += Math.max(0, num(r.get("مبلغ")));
        return round1(total);
    }
    public static Object oilPaintBudgetShare(Object count, Object total) {
        if (num(total) <= 0) return 0L;
        return round1(Math.max(0, Math.min(num(total),
                num(count))) / num(total) * 100);
    }
    public static Object oilPaintBudgetLabel(Object count, Object total) {
        double share = num(oilPaintBudgetShare(count, total));
        if (share >= 40) return "مهيمن";
        if (share >= 25) return "كبير";
        if (share >= 12) return "متوسط";
        return "صغير";
    }
    public static Object novelPagesDiff(Object goal, Object done) {
        return round2(num(done) - num(goal));
    }
    public static Object novelPagesPercent(Object goal,
                                            Object done) {
        if (num(goal) == 0)
            return num(done) > 0 ? 100L : 0L;
        return round1((num(done) - num(goal))
                / Math.abs(num(goal)) * 100);
    }
    public static Object novelPagesDirection(Object goal,
                                              Object done) {
        if (num(done) > num(goal)) return "فوق الهدف";
        if (num(done) < num(goal)) return "تحت الهدف";
        return "مطابق";
    }
    public static Object morningCodingFocusGain(Object first, Object current) {
        return round1(num(current) - num(first));
    }
    public static Object morningCodingFocusLevel(Object index) {
        double v = num(index);
        if (v >= 90) return "ممتاز";
        if (v >= 75) return "جيد";
        if (v >= 55) return "متوسط";
        return "ضعيف";
    }
    public static Object morningCodingFocusAverage(Object items) {
        List<Map<String, Object>> words = namedRows(items,
                new String[][]{{"مؤشر", "index", "0"}});
        if (words.isEmpty()) return 0L;
        double total = 0;
        for (Map<String, Object> r : words)
            total += Math.max(0, Math.min(100, num(r.get("مؤشر"))));
        return round1(total / words.size());
    }
    public static Object readingWritingDayTotal(Object reading, Object writing) {
        return round1(Math.max(0, num(reading))
                + Math.max(0, num(writing)));
    }
    public static Object readingNightShare(Object reading,
                                          Object writing) {
        double total = num(readingWritingDayTotal(reading, writing));
        if (total <= 0) return 0L;
        return round1(Math.max(0, num(reading)) / total * 100);
    }
    public static Object readingWritingDayState(Object reading, Object writing) {
        double total = num(readingWritingDayTotal(reading, writing));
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
    public static Object sideContentPanelWidthDp(Object name) {
        return tableValue(SIDE_CONTENT_PANEL_WIDTHS, name);
    }
    public static Object contentCardRadiusDp(Object name) {
        return tableValue(CONTENT_CARD_RADII, name);
    }
    public static Object contentCardPaddingDp(Object name) {
        return tableValue(CONTENT_CARD_PADDINGS, name);
    }
    public static Object cardIconSizeDp(Object name) {
        return tableValue(CARD_ICON_SIZES, name);
    }
    public static Object normalizeCarpentryWorkshopCode(Object value) {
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
    public static Object isValidCarpentryWorkshopCode(Object value) {
        return !text(normalizeCarpentryWorkshopCode(value)).isEmpty();
    }
    public static Object carpentryWorkshopCodeNumber(Object value) {
        String code = text(normalizeCarpentryWorkshopCode(value));
        return code.isEmpty() ? -1L
                : (long) Integer.parseInt(code.substring(3));
    }
    public static Object shoeRackLengthLabel(Object centimeters) {
        double v = num(centimeters);
        if (v < 80 || v > 200) return "غير محسوبة";
        if (v <= 100) return "ضيق";
        if (v <= 140) return "متوازن";
        if (v <= 170) return "واسع";
        return "واسع جداً";
    }
    public static Object shoeRackLengthLeft(Object centimeters) {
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
    public static Object calligraphySessionsLeft(Object total,
                                          Object attended) {
        return sessionLeft(total, attended);
    }
    public static Object calligraphySessionPrice(Object totalPrice,
                                          Object total) {
        return sessionPrice(totalPrice, total);
    }
    public static Object smallTheatreTotal(Object amount,
                                           Object pricePerHour,
                                           Object kits) {
        return round2(Math.max(0, num(amount))
                * Math.max(0, num(pricePerHour))
                * Math.max(0, (int) num(kits)));
    }
    public static Object smallTheatreShare(Object amount,
                                           Object pricePerHour,
                                           Object kits) {
        if (num(kits) <= 0) return 0L;
        return round2(num(smallTheatreTotal(amount, pricePerHour,
                kits)) / num(kits));
    }
    public static Object potteryLeft(Object total,
                                         Object attended) {
        return sessionLeft(total, attended);
    }
    public static Object potteryPrice(Object totalPrice,
                                          Object total) {
        return sessionPrice(totalPrice, total);
    }
    public static Object classicGuitarWorkshopsLeft(Object total, Object used) {
        return sessionLeft(total, used);
    }
    public static Object classicGuitarWorkshopPrice(Object totalPrice,
                                        Object total) {
        return sessionPrice(totalPrice, total);
    }
    public static Object balloonTripTotal(Object seats,
                                              Object pricePerSeat) {
        return round2(Math.max(0, (int) num(seats))
                * Math.max(0, num(pricePerSeat)));
    }
    public static Object balloonTripBalance(Object seats,
                                        Object pricePerSeat,
                                        Object deposit) {
        return round2(Math.max(0,
                num(balloonTripTotal(seats, pricePerSeat))
                        - Math.max(0, num(deposit))));
    }
    public static Object billiardHallTotal(Object passengers,
                                       Object passengerPrice,
                                       Object meals,
                                       Object mealPrice) {
        return round2(Math.max(0, (int) num(passengers))
                        * Math.max(0, num(passengerPrice))
                + Math.max(0, (int) num(meals))
                        * Math.max(0, num(mealPrice)));
    }
    public static Object billiardHallPassengerShare(Object passengers,
                                            Object passengerPrice,
                                            Object meals,
                                            Object mealPrice) {
        if (num(passengers) <= 0) return 0L;
        return round2(num(billiardHallTotal(passengers, passengerPrice,
                meals, mealPrice)) / num(passengers));
    }
    public static Object tableTennisTotal(Object amount,
                                     Object pricePerHour,
                                     Object courts) {
        return round2(Math.max(0, num(amount))
                * Math.max(0, num(pricePerHour))
                * Math.max(0, (int) num(courts)));
    }
    public static Object tableTennisShare(Object amount,
                                     Object pricePerHour,
                                     Object courts) {
        if (num(courts) <= 0) return 0L;
        return round2(num(tableTennisTotal(amount, pricePerHour,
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
    public static Object seaTripItemsMissing(Object items) {
        return leftTotals(items, "عدد", "جاهز",
                "count", "ready")[0];
    }
    public static Object seaTripBagPercent(Object items) {
        long[] t = leftTotals(items, "عدد", "جاهز",
                "count", "ready");
        return percent(t[1], t[2]);
    }
    public static Object sewingDrawersLeft(Object items) {
        return leftTotals(items, "أدراج", "مرتبة",
                "shelves", "sorted")[0];
    }
    public static Object sewingDrawersPercent(Object items) {
        long[] t = leftTotals(items, "أدراج", "مرتبة",
                "shelves", "sorted");
        return percent(t[1], t[2]);
    }
    public static Object watercolorPaintsMissing(Object items) {
        return leftTotals(items, "عدد", "متوفر",
                "count", "available")[0];
    }
    public static Object watercolorPaintsStockPercent(Object items) {
        long[] t = leftTotals(items, "عدد", "متوفر",
                "count", "available");
        return percent(t[1], t[2]);
    }
    public static Object poemMemorizationWordsLeft(Object items) {
        return leftTotals(items, "أبيات", "حفظت",
                "words", "mastered")[0];
    }
    public static Object poemMemorizationPercent(Object items) {
        long[] t = leftTotals(items, "أبيات", "حفظت",
                "words", "mastered");
        return percent(t[1], t[2]);
    }
    public static Object oldCoinsLeft(Object items) {
        return leftTotals(items, "عملات", "مرتبة",
                "coins", "sorted")[0];
    }
    public static Object oldCoinsPercent(Object items) {
        long[] t = leftTotals(items, "عملات", "مرتبة",
                "coins", "sorted");
        return percent(t[1], t[2]);
    }
    public static Object fieldPaintingItemsMissing(Object items) {
        return leftTotals(items, "عدد", "جاهز",
                "count", "ready")[0];
    }
    public static Object fieldPaintingKitPercent(Object items) {
        long[] t = leftTotals(items, "عدد", "جاهز",
                "count", "ready");
        return percent(t[1], t[2]);
    }
    public static Object homeAcChecksOverdue(Object items) {
        long count = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"أيام_باقية", "days_left", "30"},
                        {"تم", "done", "false"}}))
            if ((int) num(r.get("أيام_باقية")) < 0
                    && !truthy(r.get("تم"))) count++;
        return count;
    }
    public static Object homeAcCheckNext(Object items) {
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
            "رسم_ميزانية_أدوات_رسم_زيتي",
            "رسم_هدف_صفحات_قراءة_رواية",
            "رسم_مؤشر_تركيز_برمجة_صباحي",
            "رسم_ساعات_قراءة_وكتابة_هادية",
            "منتقي_عرض_لوحة_محتوى_جانبية",
            "منتقي_استدارة_بطاقة_محتوى_هادية",
            "منتقي_حشوة_بطاقة_محتوى",
            "منتقي_حجم_أيقونة_بطاقة_هادية",
            "حقل_رمز_ورشة_نجارة",
            "حقل_طول_رف_أحذية_يدوي",
            "بطاقة_حصص_خط_عربي_هادية",
            "لوحة_تجهيز_حقيبة_رحلة_بحرية",
            "بطاقة_استئجار_مسرح_صغير",
            "لوحة_تنظيم_أدراج_أدوات_خياطة",
            "بطاقة_ورش_فخار_هادية",
            "لوحة_جرد_ألوان_مائية",
            "بطاقة_دروس_جيتار_كلاسيك",
            "لوحة_متابعة_حفظ_قصائد_هادي",
            "بطاقة_رحلة_منطاد_هادية",
            "لوحة_ترتيب_عملات_قديمة",
            "بطاقة_حجز_صالة_بلياردو_هادية",
            "لوحة_تجهيز_عدة_رسم_ميداني",
            "بطاقة_حجز_صالة_تنس_طاولة",
            "لوحة_فحص_مكيفات_منزلية"};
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
    private static List<Map<String, Object>> validateOilPaintBudget(
            Object value) {
        List<Map<String, Object>> words = namedItems(value, 2, 12,
                "رسم_ميزانية_أدوات_رسم_زيتي", new String[][]{
                {"مبلغ", "amount", "0"}});
        double total = num(oilPaintBudgetTotal(words));
        if (total <= 0)
            throw new RuntimeException(
                    "ميزانية أدوات الرسم الزيتي لازم إجمالي موجب");
        List<Map<String, Object>> out = new ArrayList<>();
        double cumulative = 0;
        for (Map<String, Object> r : words) {
            double count = num(r.get("مبلغ"));
            if (count < 0)
                throw new RuntimeException(
                        "مبلغ بند أدوات الرسم الزيتي ماينفعش سالباً");
            cumulative += count;
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("مبلغ", norm(count));
            e.put("إجمالي", norm(total));
            e.put("نسبة", oilPaintBudgetShare(count, total));
            e.put("تراكمي", oilPaintBudgetShare(cumulative, total));
            e.put("وصف", oilPaintBudgetLabel(count, total));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateNovelPages(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 10,
                "رسم_هدف_صفحات_قراءة_رواية", new String[][]{
                {"هدف", "goal", "0"},
                {"أنجز", "done", "0"}})) {
            double goal = num(r.get("هدف"));
            double done = num(r.get("أنجز"));
            if (goal < 0 || done < 0)
                throw new RuntimeException(
                        "قيم هدف صفحات الرواية وإنجازها ماينفعش تكون سالبة");
            if (goal == 0 && done == 0)
                throw new RuntimeException(
                        "عنصر صفحات الرواية لازم قيمة موجبة على الأقل");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("هدف", norm(goal));
            e.put("أنجز", norm(done));
            e.put("فرق", novelPagesDiff(goal, done));
            e.put("نسبة_انحراف", novelPagesPercent(goal, done));
            e.put("اتجاه", novelPagesDirection(goal, done));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateMorningFocus(
            Object value) {
        List<Map<String, Object>> words = namedItems(value, 2, 12,
                "رسم_مؤشر_تركيز_برمجة_صباحي", new String[][]{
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
            e.put("تغير_عن_أول", morningCodingFocusGain(first, index));
            e.put("مستوى", morningCodingFocusLevel(index));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateReading(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 10,
                "رسم_ساعات_قراءة_وكتابة_هادية", new String[][]{
                {"قراءة", "reading", "0"},
                {"كتابة", "writing", "0"}})) {
            double reading = num(r.get("قراءة"));
            double writing = num(r.get("كتابة"));
            if (reading < 0 || writing < 0)
                throw new RuntimeException(
                        "ساعات القراءة والكتابة ماينفعش تكون سالبة");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("قراءة", norm(reading));
            e.put("كتابة", norm(writing));
            e.put("مجموع", readingWritingDayTotal(reading, writing));
            e.put("حصة_قراءة", readingNightShare(reading, writing));
            e.put("حالة", readingWritingDayState(reading, writing));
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
    private static List<Map<String, Object>> validateSeaTripBag(
            Object value) {
        return validateProgress(value, "لوحة_تجهيز_حقيبة_رحلة_بحرية",
                "عدد", "جاهز", "count", "ready", "5",
                "عدد أغراض الرحلة البحرية لازم موجب والجاهز بين صفر والعدد");
    }
    private static List<Map<String, Object>> validateSewingDrawers(
            Object value) {
        return validateProgress(value, "لوحة_تنظيم_أدراج_أدوات_خياطة",
                "أدراج", "مرتبة", "shelves", "sorted", "6",
                "أدراج أدوات الخياطة لازم موجبة والمرتبة بين صفر وعددها");
    }
    private static List<Map<String, Object>> validateWatercolorPaints(
            Object value) {
        return validateProgress(value, "لوحة_جرد_ألوان_مائية",
                "عدد", "متوفر", "count", "available", "10",
                "عدد الألوان المائية لازم موجب والمتوفر بين صفر والعدد");
    }
    private static List<Map<String, Object>> validatePoemMemorization(
            Object value) {
        return validateProgress(value, "لوحة_متابعة_حفظ_قصائد_هادي",
                "أبيات", "حفظت", "words", "mastered", "24",
                "أبيات القصائد لازم موجبة والمحفوظة بين صفر وعددها");
    }
    private static List<Map<String, Object>> validateOldCoins(
            Object value) {
        return validateProgress(value, "لوحة_ترتيب_عملات_قديمة",
                "عملات", "مرتبة", "coins", "sorted", "20",
                "عملات قديمة لازم موجبة والمرتبة بين صفر وعددها");
    }
    private static List<Map<String, Object>> validateFieldPaintingKit(
            Object value) {
        return validateProgress(value, "لوحة_تجهيز_عدة_رسم_ميداني",
                "عدد", "جاهز", "count", "ready", "8",
                "عدد أغراض الرسم الميداني لازم موجب والجاهز بين صفر والعدد");
    }
    private static List<Map<String, Object>> validateHomeAcCheck(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 24,
                "لوحة_فحص_مكيفات_منزلية", new String[][]{
                {"أيام_باقية", "days_left", "90"},
                {"تم", "done", "false"}})) {
            int days = (int) num(r.get("أيام_باقية"));
            if (days < -365 || days > 730)
                throw new RuntimeException(
                        "أيام فحص المكيفات لازم -365..730");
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
    public static Object oilPaintBudgetCostChart(ViewGroup parent,
                                                Object... args) {
        return chart(parent, args, "رسم_ميزانية_أدوات_رسم_زيتي",
                "schedule", "ميزانية أدوات الرسم الزيتي الشهرية", 260,
                SahlWaveBS::validateOilPaintBudget,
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
    public static Object oilPaintBudgetValue(Object view) {
        return chartValue(view, "رسم_ميزانية_أدوات_رسم_زيتي",
                "قيمة_ميزانية_أدوات_رسم");
    }
    public static Object updateOilPaintBudget(Object view,
                                               Object data) {
        return chartUpdate(view, data, "رسم_ميزانية_أدوات_رسم_زيتي",
                "حدث_ميزانية_أدوات_رسم", SahlWaveBS::validateOilPaintBudget);
    }
    public static Object oilPaintBudgetBiggest(Object view) {
        return chartMetric(view, "رسم_ميزانية_أدوات_رسم_زيتي",
                "أكبر_بند_أدوات_رسم", "نسبة", false);
    }

    public static Object novelReadingGoalChart(ViewGroup parent,
                                            Object... args) {
        return chart(parent, args, "رسم_هدف_صفحات_قراءة_رواية",
                "arrow_upward", "هدف صفحات قراءة الرواية", 260,
                SahlWaveBS::validateNovelPages,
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
    public static Object novelGoalValue(Object view) {
        return chartValue(view, "رسم_هدف_صفحات_قراءة_رواية",
                "قيمة_هدف_رواية");
    }
    public static Object updateNovelGoal(Object view, Object data) {
        return chartUpdate(view, data, "رسم_هدف_صفحات_قراءة_رواية",
                "حدث_هدف_رواية", SahlWaveBS::validateNovelPages);
    }
    public static Object novelPagesBest(Object view) {
        return chartMetric(view, "رسم_هدف_صفحات_قراءة_رواية",
                "أكبر_فرق_رواية", "فرق", false);
    }

    public static Object morningCodingFocusChart(ViewGroup parent,
                                                Object... args) {
        return chart(parent, args, "رسم_مؤشر_تركيز_برمجة_صباحي",
                "bolt", "مؤشر تركيز البرمجة الصباحي", 260,
                SahlWaveBS::validateMorningFocus,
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
    public static Object morningCodingFocusValue(Object view) {
        return chartValue(view, "رسم_مؤشر_تركيز_برمجة_صباحي",
                "قيمة_تركيز_برمجة_صباحي");
    }
    public static Object updateMorningCodingFocus(Object view, Object data) {
        return chartUpdate(view, data, "رسم_مؤشر_تركيز_برمجة_صباحي",
                "حدث_تركيز_برمجة_صباحي", SahlWaveBS::validateMorningFocus);
    }
    public static Object morningCodingFocusTop(Object view) {
        return chartMetric(view, "رسم_مؤشر_تركيز_برمجة_صباحي",
                "أعلى_تركيز_برمجة_صباحي", "مؤشر", false);
    }

    public static Object readingWritingChart(ViewGroup parent,
                                            Object... args) {
        return chart(parent, args, "رسم_ساعات_قراءة_وكتابة_هادية",
                "favorite", "ساعات القراءة والكتابة", 260,
                SahlWaveBS::validateReading,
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
                        float readingW = (float) (num(
                                r.get("قراءة")) / max)
                                * (right - left);
                        float writingW = (float) (num(
                                r.get("كتابة")) / max)
                                * (right - left);
                        Paint reading = paint(PALETTE[1], 1);
                        reading.setStyle(Paint.Style.FILL);
                        canvas.drawRoundRect(new RectF(left, y,
                                left + readingW, y + barH),
                                dp(c, 6), dp(c, 6), reading);
                        Paint writing = paint(PALETTE[0], 1);
                        writing.setStyle(Paint.Style.FILL);
                        canvas.drawRoundRect(new RectF(
                                left + readingW, y,
                                left + readingW + writingW,
                                y + barH), dp(c, 6), dp(c, 6),
                                writing);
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
    public static Object readingWritingValue(Object view) {
        return chartValue(view, "رسم_ساعات_قراءة_وكتابة_هادية",
                "قيمة_قراءة_وكتابة_يوم");
    }
    public static Object updateReadingWriting(Object view, Object data) {
        return chartUpdate(view, data, "رسم_ساعات_قراءة_وكتابة_هادية",
                "حدث_قراءة_وكتابة", SahlWaveBS::validateReading);
    }
    public static Object readingWritingPeakDay(Object view) {
        return chartMetric(view, "رسم_ساعات_قراءة_وكتابة_هادية",
                "أعلى_قراءة_وكتابة_يوم", "مجموع", false);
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
    public static Object sideContentPanelWidthPicker(ViewGroup parent,
                                               Object... args) {
        return optionPicker(parent, args, "منتقي_عرض_لوحة_محتوى_جانبية",
                "tune", SIDE_CONTENT_PANEL_WIDTHS);
    }
    public static Object sideContentPanelWidthValue(Object view) {
        return optionValue(view, "منتقي_عرض_لوحة_محتوى_جانبية",
                "قيمة_عرض_لوحة_محتوى");
    }
    public static Object setSideContentPanelWidth(Object view,
                                            Object value) {
        return setOption(view, "منتقي_عرض_لوحة_محتوى_جانبية",
                "عين_عرض_لوحة_محتوى", SIDE_CONTENT_PANEL_WIDTHS, value);
    }
    public static Object sideContentPanelWidthOf(Object view) {
        return sideContentPanelWidthDp(sideContentPanelWidthValue(view));
    }
    public static Object contentCardRadiusPicker(ViewGroup parent,
                                            Object... args) {
        return optionPicker(parent, args, "منتقي_استدارة_بطاقة_محتوى_هادية",
                "menu", CONTENT_CARD_RADII);
    }
    public static Object contentCardRadiusValue(Object view) {
        return optionValue(view, "منتقي_استدارة_بطاقة_محتوى_هادية",
                "قيمة_استدارة_بطاقة_محتوى");
    }
    public static Object setContentCardRadius(Object view, Object value) {
        return setOption(view, "منتقي_استدارة_بطاقة_محتوى_هادية",
                "عين_استدارة_بطاقة_محتوى", CONTENT_CARD_RADII, value);
    }
    public static Object contentCardRadiusOf(Object view) {
        return contentCardRadiusDp(contentCardRadiusValue(view));
    }
    public static Object contentCardPaddingPicker(ViewGroup parent,
                                           Object... args) {
        return optionPicker(parent, args, "منتقي_حشوة_بطاقة_محتوى",
                "apps", CONTENT_CARD_PADDINGS);
    }
    public static Object contentCardPaddingValue(Object view) {
        return optionValue(view, "منتقي_حشوة_بطاقة_محتوى",
                "قيمة_حشوة_بطاقة_محتوى");
    }
    public static Object setContentCardPadding(Object view, Object value) {
        return setOption(view, "منتقي_حشوة_بطاقة_محتوى",
                "عين_حشوة_بطاقة_محتوى", CONTENT_CARD_PADDINGS, value);
    }
    public static Object contentCardPaddingOf(Object view) {
        return contentCardPaddingDp(contentCardPaddingValue(view));
    }
    public static Object cardIconSizePicker(ViewGroup parent,
                                             Object... args) {
        return optionPicker(parent, args, "منتقي_حجم_أيقونة_بطاقة_هادية",
                "menu", CARD_ICON_SIZES);
    }
    public static Object cardIconSizeValue(Object view) {
        return optionValue(view, "منتقي_حجم_أيقونة_بطاقة_هادية",
                "قيمة_حجم_أيقونة_بطاقة");
    }
    public static Object setCardIconSize(Object view, Object value) {
        return setOption(view, "منتقي_حجم_أيقونة_بطاقة_هادية",
                "عين_حجم_أيقونة_بطاقة", CARD_ICON_SIZES, value);
    }
    public static Object cardIconSizeOf(Object view) {
        return cardIconSizeDp(cardIconSizeValue(view));
    }

    // ---------------- حقول ----------------
    public static Object carpentryWorkshopCodeInput(ViewGroup parent,
                                             Object... args) {
        String kind = "حقل_رمز_ورشة_نجارة";
        arity(args, 1, 3, kind);
        Object[] cb = new Object[1];
        Object[] rest = splitCb(args, cb);
        String title = text(rest[0]);
        String raw = rest.length > 1 && rest[1] != null
                ? text(rest[1]) : "";
        String value = raw.isEmpty() ? ""
                : text(normalizeCarpentryWorkshopCode(raw));
        if (!raw.isEmpty() && value.isEmpty())
            throw new RuntimeException(
                    "رمز ورشة النجارة لازم بصيغة ABC123");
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
                    : text(normalizeCarpentryWorkshopCode(typed));
            if (!typed.isEmpty() && normalized.isEmpty()) {
                status.setText("الصيغة لازم ABC123");
                return;
            }
            setValue(m, "value", normalized);
        });
        return box;
    }
    public static Object carpentryWorkshopCodeValue(Object view) {
        return handle(view, "حقل_رمز_ورشة_نجارة",
                "قيمة_رمز_ورشة_نجارة").get("value");
    }
    public static Object setCarpentryWorkshopCode(Object view, Object value) {
        Map<String, Object> m = handle(view, "حقل_رمز_ورشة_نجارة",
                "عين_رمز_ورشة_نجارة");
        String raw = text(value);
        String normalized = raw.isEmpty() ? ""
                : text(normalizeCarpentryWorkshopCode(raw));
        if (!raw.isEmpty() && normalized.isEmpty())
            throw new RuntimeException(
                    "رمز ورشة النجارة لازم بصيغة ABC123");
        setValue(m, "value", normalized);
        return normalized;
    }
    public static Object carpentryWorkshopCodeValid(Object view) {
        return isValidCarpentryWorkshopCode(carpentryWorkshopCodeValue(view));
    }
    private static Object parseShoeRackLength(Object value) {
        if (value == null || text(value).trim().isEmpty())
            return null;
        String s = arabicDigits(text(value).trim());
        if (!s.matches("\\d+(\\.\\d+)?"))
            throw new RuntimeException(
                    "طول رف الأحذية لازم رقماً بين 80 و200");
        double v = num(value);
        if (v < 80 || v > 200)
            throw new RuntimeException(
                    "طول رف الأحذية اليدوي لازم 80..200");
        return norm(v);
    }
    private static Map<String, Object> shoeRackLengthDict(Object v) {
        Map<String, Object> out = new LinkedHashMap<>();
        if (v == null) {
            out.put("قيمة", null);
            out.put("وصف", "غير محسوبة");
            out.put("باقي", null);
            out.put("مدخلة", false);
        } else {
            out.put("قيمة", v);
            out.put("وصف", shoeRackLengthLabel(v));
            out.put("باقي", shoeRackLengthLeft(v));
            out.put("مدخلة", true);
        }
        return out;
    }
    public static Object shoeRackLengthInput(ViewGroup parent,
                                              Object... args) {
        String kind = "حقل_طول_رف_أحذية_يدوي";
        arity(args, 1, 3, kind);
        Object[] cb = new Object[1];
        Object[] rest = splitCb(args, cb);
        String title = text(rest[0]);
        Object value = rest.length > 1
                ? parseShoeRackLength(rest[1]) : null;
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
                + text(shoeRackLengthDict(value).get("وصف"))
                + " — عرض يدوي، مش قياس تلقائي", 13f,
                SahlUI.TEXT_DIM, false);
        content.addView(status, SahlUI.lp(content, 2));
        m.put("__redraw", (Runnable) () -> {
            Object v = m.get("value");
            String s = v == null ? "" : text(v);
            if (!input.getText().toString().equals(s))
                input.setText(s);
            status.setText("الوصف: "
                    + text(shoeRackLengthDict(v).get("وصف"))
                    + " — عرض يدوي، مش قياس تلقائي");
        });
        actionButton(content, "تأكيد العرض", true, () -> {
            try {
                Object parsed = parseShoeRackLength(
                        input.getText().toString());
                Object old = m.get("value");
                if (old == null ? parsed != null
                        : !old.equals(parsed)) {
                    m.put("value", parsed);
                    redraw(m);
                    fire(m, shoeRackLengthDict(parsed));
                }
            } catch (RuntimeException e) {
                status.setText(e.getMessage());
            }
        });
        return box;
    }
    public static Object shoeRackLengthValue(Object view) {
        return shoeRackLengthDict(handle(view, "حقل_طول_رف_أحذية_يدوي",
                "قيمة_طول_رف_أحذية").get("value"));
    }
    public static Object setShoeRackLength(Object view, Object value) {
        Map<String, Object> m = handle(view, "حقل_طول_رف_أحذية_يدوي",
                "عين_طول_رف_أحذية");
        Object parsed = parseShoeRackLength(value);
        Object old = m.get("value");
        if (old == null ? parsed != null : !old.equals(parsed)) {
            m.put("value", parsed);
            redraw(m);
            fire(m, shoeRackLengthDict(parsed));
        }
        return shoeRackLengthDict(parsed);
    }
    public static Object shoeRackLengthLabelOf(Object view) {
        return shoeRackLengthValue(view) instanceof Map
                ? ((Map<?, ?>) shoeRackLengthValue(view)).get("وصف")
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


    public static Object seaTripBagBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_تجهيز_حقيبة_رحلة_بحرية",
                "apps", "تجهيز حقيبة رحلة بحرية",
                SahlWaveBS::validateSeaTripBag,
                items -> "ناقص: " + text(seaTripItemsMissing(items)) + " غرض — جاهز " + text(seaTripBagPercent(items)) + "%",
                item -> text(item.get("جاهز")) + "/" + text(item.get("عدد")),
                "جهز غرض",
                item -> item.put("جاهز", (long) Math.min(
                        (int) num(item.get("عدد")),
                        (int) num(item.get("جاهز")) + 1)));
    }
    public static Object seaTripBagValue(Object view) {
        return boardValue(view, "لوحة_تجهيز_حقيبة_رحلة_بحرية", "قيمة_حقيبة_رحلة_بحرية");
    }
    public static Object prepareSeaTripItem(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_تجهيز_حقيبة_رحلة_بحرية", "جهز_غرض_رحلة_بحرية",
                "جاهز", "عدد", SahlWaveBS::validateSeaTripBag);
    }
    public static Object seaTripBagMissingOf(Object view) {
        return seaTripItemsMissing(chartRows(handle(view,
                "لوحة_تجهيز_حقيبة_رحلة_بحرية", "ناقص_حقيبة_رحلة_بحرية_لوحة")));
    }

    public static Object sewingDrawersBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_تنظيم_أدراج_أدوات_خياطة",
                "home", "تنظيم أدراج أدوات خياطة",
                SahlWaveBS::validateSewingDrawers,
                items -> "باقي: " + text(sewingDrawersLeft(items)) + " رف — مرتب " + text(sewingDrawersPercent(items)) + "%",
                item -> text(item.get("مرتبة")) + "/" + text(item.get("أدراج")),
                "رتب رف",
                item -> item.put("مرتبة", (long) Math.min(
                        (int) num(item.get("أدراج")),
                        (int) num(item.get("مرتبة")) + 1)));
    }
    public static Object sewingDrawersValue(Object view) {
        return boardValue(view, "لوحة_تنظيم_أدراج_أدوات_خياطة", "قيمة_أدراج_خياطة");
    }
    public static Object sortSewingDrawers(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_تنظيم_أدراج_أدوات_خياطة", "رتب_درج_أدوات_خياطة",
                "مرتبة", "أدراج", SahlWaveBS::validateSewingDrawers);
    }
    public static Object sewingDrawersLeftOf(Object view) {
        return sewingDrawersLeft(chartRows(handle(view,
                "لوحة_تنظيم_أدراج_أدوات_خياطة", "باقي_أدراج_خياطة_لوحة")));
    }

    public static Object watercolorPaintsBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_جرد_ألوان_مائية",
                "edit", "جرد ألوان مائية",
                SahlWaveBS::validateWatercolorPaints,
                items -> "ناقص: " + text(watercolorPaintsMissing(items)) + " لون — متوفر " + text(watercolorPaintsStockPercent(items)) + "%",
                item -> text(item.get("متوفر")) + "/" + text(item.get("عدد")),
                "وفر لون",
                item -> item.put("متوفر", (long) Math.min(
                        (int) num(item.get("عدد")),
                        (int) num(item.get("متوفر")) + 1)));
    }
    public static Object watercolorPaintsValue(Object view) {
        return boardValue(view, "لوحة_جرد_ألوان_مائية", "قيمة_ألوان_مائية");
    }
    public static Object stockWatercolorPaints(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_جرد_ألوان_مائية", "وفر_لون_مائي",
                "متوفر", "عدد", SahlWaveBS::validateWatercolorPaints);
    }
    public static Object watercolorPaintsMissingOf(Object view) {
        return watercolorPaintsMissing(chartRows(handle(view,
                "لوحة_جرد_ألوان_مائية", "ناقص_ألوان_مائية_لوحة")));
    }

    public static Object poemMemorizationBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_متابعة_حفظ_قصائد_هادي",
                "apps", "متابعة تدريب حفظ قصائد",
                SahlWaveBS::validatePoemMemorization,
                items -> "باقي: " + text(poemMemorizationWordsLeft(items)) + " كلمة — حفظت " + text(poemMemorizationPercent(items)) + "%",
                item -> text(item.get("حفظت")) + "/" + text(item.get("أبيات")),
                "احفظ صف",
                item -> item.put("حفظت", (long) Math.min(
                        (int) num(item.get("أبيات")),
                        (int) num(item.get("حفظت")) + 1)));
    }
    public static Object poemMemorizationValue(Object view) {
        return boardValue(view, "لوحة_متابعة_حفظ_قصائد_هادي", "قيمة_حفظ_قصائد_هادي");
    }
    public static Object advancePoemMemorizationWord(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_متابعة_حفظ_قصائد_هادي", "تقدم_بيت_قصيدة",
                "حفظت", "أبيات", SahlWaveBS::validatePoemMemorization);
    }
    public static Object poemMemorizationLeftOf(Object view) {
        return poemMemorizationWordsLeft(chartRows(handle(view,
                "لوحة_متابعة_حفظ_قصائد_هادي", "باقي_أبيات_قصائد_لوحة")));
    }

    public static Object oldCoinsBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_ترتيب_عملات_قديمة",
                "favorite", "ترتيب عملات قديمة",
                SahlWaveBS::validateOldCoins,
                items -> "باقي: " + text(oldCoinsLeft(items)) + " بطاقة — مرتب " + text(oldCoinsPercent(items)) + "%",
                item -> text(item.get("مرتبة")) + "/" + text(item.get("عملات")),
                "رتب بطاقة",
                item -> item.put("مرتبة", (long) Math.min(
                        (int) num(item.get("عملات")),
                        (int) num(item.get("مرتبة")) + 1)));
    }
    public static Object oldCoinsValue(Object view) {
        return boardValue(view, "لوحة_ترتيب_عملات_قديمة", "قيمة_عملات_قديمة");
    }
    public static Object sortOldCoins(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_ترتيب_عملات_قديمة", "رتب_عملة_قديمة",
                "مرتبة", "عملات", SahlWaveBS::validateOldCoins);
    }
    public static Object oldCoinsLeftOf(Object view) {
        return oldCoinsLeft(chartRows(handle(view,
                "لوحة_ترتيب_عملات_قديمة", "باقي_عملات_لوحة")));
    }

    public static Object fieldPaintingKitBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_تجهيز_عدة_رسم_ميداني",
                "bolt", "تجهيز عدة رسم ميداني ",
                SahlWaveBS::validateFieldPaintingKit,
                items -> "ناقص: " + text(fieldPaintingItemsMissing(items)) + " غرض — جاهز " + text(fieldPaintingKitPercent(items)) + "%",
                item -> text(item.get("جاهز")) + "/" + text(item.get("عدد")),
                "جهز غرض",
                item -> item.put("جاهز", (long) Math.min(
                        (int) num(item.get("عدد")),
                        (int) num(item.get("جاهز")) + 1)));
    }
    public static Object fieldPaintingKitValue(Object view) {
        return boardValue(view, "لوحة_تجهيز_عدة_رسم_ميداني", "قيمة_عدة_رسم_ميداني");
    }
    public static Object prepareFieldPaintingItem(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_تجهيز_عدة_رسم_ميداني", "جهز_غرض_رسم_ميداني",
                "جاهز", "عدد", SahlWaveBS::validateFieldPaintingKit);
    }
    public static Object fieldPaintingKitMissingOf(Object view) {
        return fieldPaintingItemsMissing(chartRows(handle(view,
                "لوحة_تجهيز_عدة_رسم_ميداني", "ناقص_عدة_رسم_ميداني_لوحة")));
    }

    public static Object homeAcCheckBoard(ViewGroup parent,
                                            Object... args) {
        return board(parent, args, "لوحة_فحص_مكيفات_منزلية",
                "build", "فحص مكيفات منزلية",
                SahlWaveBS::validateHomeAcCheck,
                items -> "متأخرة: "
                        + text(homeAcChecksOverdue(items))
                        + " — الأقرب بعد "
                        + text(homeAcCheckNext(items)) + " يوم",
                item -> truthy(item.get("تم")) ? "تم"
                        : "باقي " + text(item.get("أيام_باقية"))
                                + " يوم",
                "بدل حالة",
                item -> item.put("تم", !truthy(item.get("تم"))));
    }
    public static Object homeAcCheckValue(Object view) {
        return boardValue(view, "لوحة_فحص_مكيفات_منزلية",
                "قيمة_لوحة_مكيفات_منزلية");
    }
    public static Object toggleHomeAcCheckDone(Object view,
                                             Object itemName) {
        return boardToggle(view, itemName,
                "لوحة_فحص_مكيفات_منزلية", "بدل_تم_فحص_مكيف",
                SahlWaveBS::validateHomeAcCheck);
    }
    public static Object homeAcCheckOverdueOf(Object view) {
        return homeAcChecksOverdue(chartRows(handle(view,
                "لوحة_فحص_مكيفات_منزلية",
                "متأخرات_فحص_مكيفات_لوحة")));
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
            case "بطاقة_حصص_خط_عربي_هادية":
                if (num(s.get("حصص")) <= 0)
                    throw new RuntimeException(
                            "حصص الخط العربي لازم تكون موجبة");
                if (num(s.get("حضر")) < 0
                        || num(s.get("حضر")) > num(s.get("حصص")))
                    throw new RuntimeException(
                            "حصص الخط العربي المحضورة لازم بين صفر والكل");
                if (num(s.get("سعر")) < 0)
                    throw new RuntimeException(
                            "سعر حصص الخط العربي ماينفعش سالباً");
                break;
            case "بطاقة_استئجار_مسرح_صغير":
                if (num(s.get("عروض")) < 1
                        || num(s.get("عروض")) > 12)
                    throw new RuntimeException(
                            "عروض استئجار المسرح لازم 1..12");
                if (num(s.get("سعر_عرض")) < 0
                        || num(s.get("قاعات")) <= 0)
                    throw new RuntimeException(
                            "سعر عرض المسرح وعدد القاعات لازم موجبين");
                break;
            case "بطاقة_ورش_فخار_هادية":
                if (num(s.get("حصص")) <= 0)
                    throw new RuntimeException(
                            "ورش الفخار لازم تكون موجبة");
                if (num(s.get("حضر")) < 0
                        || num(s.get("حضر"))
                                > num(s.get("حصص")))
                    throw new RuntimeException(
                            "ورش الفخار المحضورة لازم بين صفر والكل");
                if (num(s.get("سعر")) < 0)
                    throw new RuntimeException(
                            "سعر ورش الفخار ماينفعش سالباً");
                break;
            case "بطاقة_دروس_جيتار_كلاسيك":
                if (num(s.get("حصص")) <= 0)
                    throw new RuntimeException(
                            "دروس الجيتار لازم تكون موجبة");
                if (num(s.get("حضر")) < 0
                        || num(s.get("حضر"))
                                > num(s.get("حصص")))
                    throw new RuntimeException(
                            "دروس الجيتار المحضورة لازم بين صفر والكل");
                if (num(s.get("سعر")) < 0)
                    throw new RuntimeException(
                            "سعر دروس الجيتار ماينفعش سالباً");
                break;
            case "بطاقة_رحلة_منطاد_هادية":
                if (num(s.get("أشخاص")) < 1
                        || num(s.get("أشخاص")) > 30)
                    throw new RuntimeException(
                            "أشخاص رحلة المنطاد لازم 1..30");
                if (num(s.get("سعر_شخص")) < 0)
                    throw new RuntimeException(
                            "سعر شخص رحلة المنطاد ماينفعش سالباً");
                if (num(s.get("عربون")) < 0
                        || num(s.get("عربون")) > num(
                                balloonTripTotal(
                                        s.get("أشخاص"),
                                        s.get("سعر_شخص"))))
                    throw new RuntimeException(
                            "عربون رحلة المنطاد لازم بين صفر والإجمالي");
                break;
            case "بطاقة_حجز_صالة_بلياردو_هادية":
                if (num(s.get("لاعبون")) < 1
                        || num(s.get("لاعبون")) > 40)
                    throw new RuntimeException(
                            "لاعبو صالة البلياردو لازم 1..40");
                if (num(s.get("سعر_لاعب")) < 0
                        || num(s.get("جولات")) < 0
                        || num(s.get("سعر_جولة")) < 0)
                    throw new RuntimeException(
                            "أسعار صالة البلياردو وجولاتها ماينفعش سالبة");
                break;
            case "بطاقة_حجز_صالة_تنس_طاولة":
                if (num(s.get("ساعات")) < 1
                        || num(s.get("ساعات")) > 8)
                    throw new RuntimeException(
                            "ساعات حجز تنس الطاولة لازم 1..8");
                if (num(s.get("سعر_ساعة")) < 0
                        || num(s.get("طاولات")) <= 0)
                    throw new RuntimeException(
                            "سعر ساعة تنس الطاولة وعدد الطاولات لازم موجبين");
                break;
            default:
                break;
        }
    }

    private static Map<String, Object> calligraphyValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("حصص", (long) (int) num(s.get("حصص")));
        out.put("حضر", (long) (int) num(s.get("حضر")));
        out.put("باقية", calligraphySessionsLeft(s.get("حصص"),
                s.get("حضر")));
        out.put("سعر_حصة", calligraphySessionPrice(s.get("سعر"),
                s.get("حصص")));
        out.put("نسبة", percent(num(s.get("حضر")),
                num(s.get("حصص"))));
        return out;
    }
    public static Object calligraphyCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_حصص_خط_عربي_هادية",
                "edit",
                new String[]{"حصص", "حضر", "سعر"},
                new Object[]{10L, 0L, 0L},
                SahlWaveBS::calligraphyValueOf,
                (s, v) -> new String[]{
                    "حضر " + text(v.get("حضر")) + " من "
                            + text(v.get("حصص")) + " لقاء",
                    "باقي " + text(v.get("باقية"))
                            + " درس — سعر الدرس "
                            + text(v.get("سعر_حصة")) + " ج.م"},
                "نسبة", "احضر حصة خط عربي",
                incrementField("حضر", "حصص"), false);
    }
    public static Object calligraphyValue(Object view) {
        return calligraphyValueOf(cardState(handle(view,
                "بطاقة_حصص_خط_عربي_هادية", "قيمة_حصص_خط_عربي_هادية")));
    }
    public static Object attendCalligraphy(Object view) {
        return cardAct(view, "بطاقة_حصص_خط_عربي_هادية",
                "احضر_حصة_خط_عربي_هادية", SahlWaveBS::calligraphyValueOf,
                incrementField("حضر", "حصص"), false);
    }
    public static Object calligraphyLeftOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_حصص_خط_عربي_هادية", "باقي_خط_عربي_هادي_بطاقة"));
        return calligraphySessionsLeft(s.get("حصص"), s.get("حضر"));
    }

    private static Map<String, Object> smallTheatreValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("عروض", (long) (int) num(s.get("عروض")));
        out.put("قاعات", (long) (int) num(s.get("قاعات")));
        out.put("إجمالي", smallTheatreTotal(s.get("عروض"),
                s.get("سعر_عرض"), s.get("قاعات")));
        out.put("نصيب_قاعة", smallTheatreShare(s.get("عروض"),
                s.get("سعر_عرض"), s.get("قاعات")));
        out.put("جاهز", truthy(s.get("جاهز")));
        return out;
    }
    public static Object smallTheatreCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_استئجار_مسرح_صغير",
                "bolt",
                new String[]{"عروض", "سعر_عرض", "قاعات", "جاهز"},
                new Object[]{2L, 0L, 1L, false},
                SahlWaveBS::smallTheatreValueOf,
                (s, v) -> new String[]{
                    text(v.get("قاعات")) + " مسرح لمدة "
                            + text(v.get("عروض")) + " قراءةة",
                    "الإجمالي " + text(v.get("إجمالي"))
                            + " ج.م — نصيب المسرح "
                            + text(v.get("نصيب_قاعة")) + " ج.م",
                    truthy(v.get("جاهز")) ? "جاهز" : "مش جاهز"},
                null, "بدل جاهزية المسرح",
                toggleField("جاهز"), true);
    }
    public static Object smallTheatreValue(Object view) {
        return smallTheatreValueOf(cardState(handle(view,
                "بطاقة_استئجار_مسرح_صغير", "قيمة_مسرح_صغير")));
    }
    public static Object toggleSmallTheatreReady(Object view) {
        return cardAct(view, "بطاقة_استئجار_مسرح_صغير",
                "بدل_جاهزية_مسرح_صغير", SahlWaveBS::smallTheatreValueOf,
                toggleField("جاهز"), true);
    }
    public static Object smallTheatreTotalOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_استئجار_مسرح_صغير", "إجمالي_مسرح_صغير_بطاقة"));
        return smallTheatreTotal(s.get("عروض"), s.get("سعر_عرض"),
                s.get("قاعات"));
    }

    private static Map<String, Object> potteryValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("حصص", (long) (int) num(s.get("حصص")));
        out.put("حضر", (long) (int) num(s.get("حضر")));
        out.put("باقية", potteryLeft(s.get("حصص"),
                s.get("حضر")));
        out.put("سعر_الدرس", potteryPrice(s.get("سعر"),
                s.get("حصص")));
        out.put("نسبة", percent(num(s.get("حضر")),
                num(s.get("حصص"))));
        return out;
    }
    public static Object potteryLessonsCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_ورش_فخار_هادية",
                "apps",
                new String[]{"حصص", "حضر", "سعر"},
                new Object[]{24L, 0L, 0L},
                SahlWaveBS::potteryValueOf,
                (s, v) -> new String[]{
                    "حضر " + text(v.get("حضر")) + " من "
                            + text(v.get("حصص")) + " حصة",
                    "باقي " + text(v.get("باقية"))
                            + " حصة — سعر الحصة "
                            + text(v.get("سعر_الدرس")) + " ج.م"},
                "نسبة", "احضر درس فخار",
                incrementField("حضر", "حصص"), false);
    }
    public static Object potteryValue(Object view) {
        return potteryValueOf(cardState(handle(view,
                "بطاقة_ورش_فخار_هادية", "قيمة_ورش_فخار")));
    }
    public static Object attendPotteryLesson(Object view) {
        return cardAct(view, "بطاقة_ورش_فخار_هادية",
                "احضر_ورشة_فخار", SahlWaveBS::potteryValueOf,
                incrementField("حضر", "حصص"), false);
    }
    public static Object potteryLeftOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_ورش_فخار_هادية",
                "باقي_ورش_فخار_بطاقة"));
        return potteryLeft(s.get("حصص"), s.get("حضر"));
    }

    private static Map<String, Object> classicGuitarValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("حصص", (long) (int) num(s.get("حصص")));
        out.put("حضر", (long) (int) num(s.get("حضر")));
        out.put("باقية", classicGuitarWorkshopsLeft(s.get("حصص"),
                s.get("حضر")));
        out.put("سعر_درس_جيتار", classicGuitarWorkshopPrice(s.get("سعر"),
                s.get("حصص")));
        out.put("نسبة", percent(num(s.get("حضر")),
                num(s.get("حصص"))));
        return out;
    }
    public static Object classicGuitarWorkshopCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_دروس_جيتار_كلاسيك",
                "apps",
                new String[]{"حصص", "حضر", "سعر"},
                new Object[]{20L, 0L, 0L},
                SahlWaveBS::classicGuitarValueOf,
                (s, v) -> new String[]{
                    "لعب " + text(v.get("حضر")) + " من "
                            + text(v.get("حصص")) + " مباراة",
                    "باقي " + text(v.get("باقية"))
                            + " حصة — سعر الحصة "
                            + text(v.get("سعر_درس_جيتار")) + " ج.م"},
                "نسبة", "احضر ورشة جيتار كلاسيك",
                incrementField("حضر", "حصص"), false);
    }
    public static Object classicGuitarValue(Object view) {
        return classicGuitarValueOf(cardState(handle(view,
                "بطاقة_دروس_جيتار_كلاسيك", "قيمة_دروس_جيتار")));
    }
    public static Object attendClassicGuitarWorkshop(Object view) {
        return cardAct(view, "بطاقة_دروس_جيتار_كلاسيك",
                "احضر_درس_جيتار", SahlWaveBS::classicGuitarValueOf,
                incrementField("حضر", "حصص"), false);
    }
    public static Object classicGuitarLeftOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_دروس_جيتار_كلاسيك",
                "باقي_دروس_جيتار_بطاقة"));
        return classicGuitarWorkshopsLeft(s.get("حصص"), s.get("حضر"));
    }

    private static Map<String, Object> balloonTripValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("أشخاص", (long) (int) num(s.get("أشخاص")));
        out.put("إجمالي", balloonTripTotal(s.get("أشخاص"),
                s.get("سعر_شخص")));
        out.put("عربون", norm(num(s.get("عربون"))));
        out.put("باقي", balloonTripBalance(s.get("أشخاص"),
                s.get("سعر_شخص"), s.get("عربون")));
        out.put("نسبة_عربون", percent(num(s.get("عربون")),
                num(balloonTripTotal(s.get("أشخاص"),
                        s.get("سعر_شخص")))));
        out.put("مؤكد", truthy(s.get("مؤكد")));
        return out;
    }
    public static Object balloonTripCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_رحلة_منطاد_هادية",
                "home",
                new String[]{"أشخاص", "سعر_شخص", "عربون", "مؤكد"},
                new Object[]{4L, 0L, 0L, false},
                SahlWaveBS::balloonTripValueOf,
                (s, v) -> new String[]{
                    text(v.get("أشخاص")) + " شخص — الإجمالي "
                            + text(v.get("إجمالي")) + " ج.م",
                    "عربون " + text(v.get("عربون"))
                            + " ج.م — باقي " + text(v.get("باقي"))
                            + " ج.م",
                    truthy(v.get("مؤكد")) ? "مؤكد" : "مش مؤكد"},
                "نسبة_عربون", "بدل تأكيد المنطاد",
                toggleField("مؤكد"), true);
    }
    public static Object balloonTripValue(Object view) {
        return balloonTripValueOf(cardState(handle(view,
                "بطاقة_رحلة_منطاد_هادية", "قيمة_منطاد")));
    }
    public static Object toggleBalloonTripConfirm(Object view) {
        return cardAct(view, "بطاقة_رحلة_منطاد_هادية",
                "بدل_تأكيد_منطاد", SahlWaveBS::balloonTripValueOf,
                toggleField("مؤكد"), true);
    }
    public static Object balloonTripBalanceOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_رحلة_منطاد_هادية", "باقي_منطاد_بطاقة"));
        return balloonTripBalance(s.get("أشخاص"),
                s.get("سعر_شخص"), s.get("عربون"));
    }

    private static Map<String, Object> billiardHallValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("لاعبون", (long) (int) num(s.get("لاعبون")));
        out.put("جولات", (long) (int) num(s.get("جولات")));
        out.put("إجمالي", billiardHallTotal(s.get("لاعبون"),
                s.get("سعر_لاعب"), s.get("جولات"),
                s.get("سعر_جولة")));
        out.put("نصيب_لاعب", billiardHallPassengerShare(s.get("لاعبون"),
                s.get("سعر_لاعب"), s.get("جولات"),
                s.get("سعر_جولة")));
        out.put("جاهز", truthy(s.get("جاهز")));
        return out;
    }
    public static Object billiardHallCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_حجز_صالة_بلياردو_هادية",
                "favorite",
                new String[]{"لاعبون", "سعر_لاعب", "جولات",
                        "سعر_جولة", "جاهز"},
                new Object[]{4L, 0L, 0L, 0L, false},
                SahlWaveBS::billiardHallValueOf,
                (s, v) -> new String[]{
                    text(v.get("لاعبون")) + " لاعب و"
                            + text(v.get("جولات")) + " جولة",
                    "الإجمالي " + text(v.get("إجمالي"))
                            + " ج.م — نصيب اللاعب "
                            + text(v.get("نصيب_لاعب")) + " ج.م",
                    truthy(v.get("جاهز")) ? "جاهز" : "مش جاهز"},
                null, "بدل جاهزية البلياردو",
                toggleField("جاهز"), true);
    }
    public static Object billiardHallValue(Object view) {
        return billiardHallValueOf(cardState(handle(view,
                "بطاقة_حجز_صالة_بلياردو_هادية", "قيمة_صالة_بلياردو")));
    }
    public static Object toggleBilliardHallReady(Object view) {
        return cardAct(view, "بطاقة_حجز_صالة_بلياردو_هادية",
                "بدل_جاهزية_صالة_بلياردو", SahlWaveBS::billiardHallValueOf,
                toggleField("جاهز"), true);
    }
    public static Object billiardHallTotalOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_حجز_صالة_بلياردو_هادية", "إجمالي_صالة_بلياردو_بطاقة"));
        return billiardHallTotal(s.get("لاعبون"), s.get("سعر_لاعب"),
                s.get("جولات"), s.get("سعر_جولة"));
    }

    private static Map<String, Object> tableTennisValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("ساعات", (long) (int) num(s.get("ساعات")));
        out.put("طاولات", (long) (int) num(s.get("طاولات")));
        out.put("إجمالي", tableTennisTotal(s.get("ساعات"),
                s.get("سعر_ساعة"), s.get("طاولات")));
        out.put("نصيب_طاولة", tableTennisShare(s.get("ساعات"),
                s.get("سعر_ساعة"), s.get("طاولات")));
        out.put("مؤكد", truthy(s.get("مؤكد")));
        return out;
    }
    public static Object tableTennisCourtCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_حجز_صالة_تنس_طاولة",
                "bolt",
                new String[]{"ساعات", "سعر_ساعة", "طاولات", "مؤكد"},
                new Object[]{2L, 0L, 1L, false},
                SahlWaveBS::tableTennisValueOf,
                (s, v) -> new String[]{
                    text(v.get("طاولات")) + " طاولاتة لمدة "
                            + text(v.get("ساعات")) + " ساعة",
                    "الإجمالي " + text(v.get("إجمالي"))
                            + " ج.م — نصيب الطاولاتة "
                            + text(v.get("نصيب_طاولة")) + " ج.م",
                    truthy(v.get("مؤكد")) ? "مؤكد" : "مش مؤكد"},
                null, "بدل تأكيد التنس",
                toggleField("مؤكد"), true);
    }
    public static Object tableTennisValue(Object view) {
        return tableTennisValueOf(cardState(handle(view,
                "بطاقة_حجز_صالة_تنس_طاولة", "قيمة_صالة_تنس_طاولة")));
    }
    public static Object toggleTableTennisConfirm(Object view) {
        return cardAct(view, "بطاقة_حجز_صالة_تنس_طاولة",
                "بدل_تأكيد_تنس_طاولة", SahlWaveBS::tableTennisValueOf,
                toggleField("مؤكد"), true);
    }
    public static Object tableTennisTotalOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_حجز_صالة_تنس_طاولة", "إجمالي_تنس_طاولة_بطاقة"));
        return tableTennisTotal(s.get("ساعات"), s.get("سعر_ساعة"),
                s.get("طاولات"));
    }
}
