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
 * موجة BF — أندرويد وتصميم: نفقات مقهى أسبوعية بحصة
 * وتراكمي وخطة مراجعة دروس شهرية ومؤشر هدوء مسائي
 * وتمارين صباحاً ومساءً بالدقائق (Canvas)، منتقيات
 * ارتفاع شريط بحث وسمك خط فاصل ومسافة بطاقات أفقية
 * وحجم أيقونة زر دائري، حقلا رمز استوديو تصميم شكلي
 * وارتفاع مكتب يدوي، وبطاقات ولوحات زجاجية (تايكوندو/
 * خيمة شاطئ/بيانو/محاضرات/يخت نهري/اسكواش/نجارة/
 * حقيبة سباحة/أرفف مطبخ/خيوط تطريز/إملاء/أقراص
 * موسيقى/عدة تصوير خارجي/طفايات حريق).
 * نفس دلالات wave_bf_android.py.
 * حدود: البيانات المعطاة حالة وردود، مش حصص ولا تأجير
 * ولا رحلة ولا حجز ولا فحص حقيقي؛ مؤشر الهدوء ودقائق
 * التمارين أرقام معطاة مش قياس حالة نفسية ولا تتبع
 * لياقة؛ المنتقيات قيم dp معلنة، ورمز الاستوديو AB1234
 * تنسيق شكلي مش حجز، وارتفاع المكتب يدوي ومرجع 75 سم
 * معلن للمقارنة مش توصية أرجونومية؛ الزجاج تدرج شفاف
 * بلمعة وحدود، والضبابية الحقيقية في زجاج_سائل API 31+.
 * لم يتم اختبار هذه الموجة على هاتف Galaxy A72 الحقيقي.
 */
public final class SahlWaveBF {
    private SahlWaveBF() {}

    private static final int[] PALETTE = {
        0xFF335C67, 0xFFB07D4F, 0xFF6B7F59,
        0xFF8A7B5C, 0xFF2E6E6A, 0xFF7A8B6F,
        0xFF9C6644, 0xFF546E7A};
    private static final String[][] SEARCH_BAR_HEIGHTS = {
        {"مدمجة", "48"}, {"متوازنة", "56"}, {"مريحة", "64"}, {"واسعة", "72"}};
    private static final String[][] DIVIDER_THICKNESSES = {
        {"رفيع", "1"}, {"متوازن", "2"}, {"سميك", "3"}, {"أسمك", "4"}};
    private static final String[][] CARD_ROW_GAPS = {
        {"مدمجة", "8"}, {"متوازنة", "12"}, {"مريحة", "16"}, {"واسعة", "20"}};
    private static final String[][] ROUND_BUTTON_ICON_SIZES = {
        {"صغيرة", "20"}, {"متوازنة", "24"}, {"كبيرة", "28"}, {"ضخمة", "32"}};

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
            if (kind.equals(m.get("__uiBF"))) return m;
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
                    new int[]{0xD9E9EFEA, 0xCCFFFFFF, 0xD9F1E9DC});
            g.setCornerRadius(dp(c, SahlUI.GLASS_RADIUS));
            g.setStroke(dp(c, 1), 0xAA335C67);
            box.setBackground(g);
            SahlUI.softShadow(box, SahlUI.ELEVATION_HIGH);
        } else {
            box.setBackground(bg(c, SahlUI.SURFACE, SahlUI.RADIUS));
            SahlUI.softShadow(box, SahlUI.ELEVATION);
        }
        parent.addView(box, SahlUI.lp(parent, 10));
        SahlUI.enter(box, parent.getChildCount());
        Map<String, Object> m = state(box);
        m.put("__uiBF", kind);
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
    public static Object cafeSpendingTotal(Object items) {
        double total = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"مبلغ", "amount", "0"}}))
            total += Math.max(0, num(r.get("مبلغ")));
        return round1(total);
    }
    public static Object cafeShare(Object count, Object total) {
        if (num(total) <= 0) return 0L;
        return round1(Math.max(0, Math.min(num(total),
                num(count))) / num(total) * 100);
    }
    public static Object cafeSpendingLabel(Object count, Object total) {
        double share = num(cafeShare(count, total));
        if (share >= 40) return "مهيمن";
        if (share >= 25) return "كبير";
        if (share >= 12) return "متوسط";
        return "صغير";
    }
    public static Object lessonReviewDiff(Object goal, Object done) {
        return round2(num(done) - num(goal));
    }
    public static Object lessonReviewPercent(Object goal,
                                            Object done) {
        if (num(goal) == 0)
            return num(done) > 0 ? 100L : 0L;
        return round1((num(done) - num(goal))
                / Math.abs(num(goal)) * 100);
    }
    public static Object lessonReviewDirection(Object goal,
                                              Object done) {
        if (num(done) > num(goal)) return "فوق الهدف";
        if (num(done) < num(goal)) return "تحت الهدف";
        return "مطابق";
    }
    public static Object calmGain(Object first, Object current) {
        return round1(num(current) - num(first));
    }
    public static Object calmLevel(Object index) {
        double v = num(index);
        if (v >= 90) return "ممتاز";
        if (v >= 75) return "جيد";
        if (v >= 55) return "متوسط";
        return "ضعيف";
    }
    public static Object calmAverage(Object items) {
        List<Map<String, Object>> words = namedRows(items,
                new String[][]{{"مؤشر", "index", "0"}});
        if (words.isEmpty()) return 0L;
        double total = 0;
        for (Map<String, Object> r : words)
            total += Math.max(0, Math.min(100, num(r.get("مؤشر"))));
        return round1(total / words.size());
    }
    public static Object exerciseDayTotal(Object morning, Object evening) {
        return round1(Math.max(0, num(morning))
                + Math.max(0, num(evening)));
    }
    public static Object exerciseMorningShare(Object morning,
                                          Object evening) {
        double total = num(exerciseDayTotal(morning, evening));
        if (total <= 0) return 0L;
        return round1(Math.max(0, num(morning)) / total * 100);
    }
    public static Object exerciseDayState(Object morning, Object evening) {
        double total = num(exerciseDayTotal(morning, evening));
        if (total >= 90) return "مرتفع";
        if (total >= 60) return "متوسط مرتفع";
        if (total >= 30) return "متوازن";
        return "منخفض";
    }
    private static Object tableValue(String[][] table, Object name) {
        String wanted = text(name).trim();
        for (String[] row : table)
            if (row[0].equals(wanted))
                return Long.parseLong(row[1]);
        return -1L;
    }
    public static Object searchBarHeightDp(Object name) {
        return tableValue(SEARCH_BAR_HEIGHTS, name);
    }
    public static Object dividerThicknessDp(Object name) {
        return tableValue(DIVIDER_THICKNESSES, name);
    }
    public static Object cardRowGapDp(Object name) {
        return tableValue(CARD_ROW_GAPS, name);
    }
    public static Object roundButtonIconDp(Object name) {
        return tableValue(ROUND_BUTTON_ICON_SIZES, name);
    }
    public static Object normalizeDesignStudioCode(Object value) {
        String s = arabicDigits(text(value).trim()).toUpperCase()
                .replaceAll("[\\s_-]+", "");
        java.util.regex.Matcher m = java.util.regex.Pattern
                .compile("^([A-Z]{2})(\\d{4})$").matcher(s);
        String letter;
        int number;
        if (m.matches()) {
            letter = m.group(1);
            number = Integer.parseInt(m.group(2));
        } else {
            m = java.util.regex.Pattern
                    .compile("^(\\d{4})([A-Z]{2})$").matcher(s);
            if (!m.matches()) return "";
            number = Integer.parseInt(m.group(1));
            letter = m.group(2);
        }
        if (number < 1000 || number > 9999) return "";
        return letter + number;
    }
    public static Object isValidDesignStudioCode(Object value) {
        return !text(normalizeDesignStudioCode(value)).isEmpty();
    }
    public static Object designStudioCodeNumber(Object value) {
        String code = text(normalizeDesignStudioCode(value));
        return code.isEmpty() ? -1L
                : (long) Integer.parseInt(code.substring(2));
    }
    public static Object deskHeightLabel(Object centimeters) {
        double v = num(centimeters);
        if (v < 50 || v > 140) return "غير محسوبة";
        if (v <= 65) return "منخفض";
        if (v <= 85) return "متوازن";
        if (v <= 110) return "مرتفع";
        return "مرتفع جداً";
    }
    public static Object deskHeightLeft(Object centimeters) {
        return round1(75 - num(centimeters));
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
    public static Object taekwondoSessionsLeft(Object total,
                                          Object attended) {
        return sessionLeft(total, attended);
    }
    public static Object taekwondoSessionPrice(Object totalPrice,
                                          Object total) {
        return sessionPrice(totalPrice, total);
    }
    public static Object beachTentTotal(Object amount,
                                           Object pricePerHour,
                                           Object kits) {
        return round2(Math.max(0, num(amount))
                * Math.max(0, num(pricePerHour))
                * Math.max(0, (int) num(kits)));
    }
    public static Object beachTentShare(Object amount,
                                           Object pricePerHour,
                                           Object kits) {
        if (num(kits) <= 0) return 0L;
        return round2(num(beachTentTotal(amount, pricePerHour,
                kits)) / num(kits));
    }
    public static Object pianoLeft(Object total,
                                         Object attended) {
        return sessionLeft(total, attended);
    }
    public static Object pianoPrice(Object totalPrice,
                                          Object total) {
        return sessionPrice(totalPrice, total);
    }
    public static Object carpentryWorkshopsLeft(Object total, Object used) {
        return sessionLeft(total, used);
    }
    public static Object carpentryWorkshopPrice(Object totalPrice,
                                        Object total) {
        return sessionPrice(totalPrice, total);
    }
    public static Object lectureHallTotal(Object seats,
                                              Object pricePerSeat) {
        return round2(Math.max(0, (int) num(seats))
                * Math.max(0, num(pricePerSeat)));
    }
    public static Object lectureHallBalance(Object seats,
                                        Object pricePerSeat,
                                        Object deposit) {
        return round2(Math.max(0,
                num(lectureHallTotal(seats, pricePerSeat))
                        - Math.max(0, num(deposit))));
    }
    public static Object riverYachtTotal(Object passengers,
                                       Object passengerPrice,
                                       Object meals,
                                       Object mealPrice) {
        return round2(Math.max(0, (int) num(passengers))
                        * Math.max(0, num(passengerPrice))
                + Math.max(0, (int) num(meals))
                        * Math.max(0, num(mealPrice)));
    }
    public static Object yachtPassengerShare(Object passengers,
                                            Object passengerPrice,
                                            Object meals,
                                            Object mealPrice) {
        if (num(passengers) <= 0) return 0L;
        return round2(num(riverYachtTotal(passengers, passengerPrice,
                meals, mealPrice)) / num(passengers));
    }
    public static Object squashTotal(Object amount,
                                     Object pricePerHour,
                                     Object courts) {
        return round2(Math.max(0, num(amount))
                * Math.max(0, num(pricePerHour))
                * Math.max(0, (int) num(courts)));
    }
    public static Object squashShare(Object amount,
                                     Object pricePerHour,
                                     Object courts) {
        if (num(courts) <= 0) return 0L;
        return round2(num(squashTotal(amount, pricePerHour,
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
    public static Object swimItemsMissing(Object items) {
        return leftTotals(items, "عدد", "جاهز",
                "count", "ready")[0];
    }
    public static Object swimBagPercent(Object items) {
        long[] t = leftTotals(items, "عدد", "جاهز",
                "count", "ready");
        return percent(t[1], t[2]);
    }
    public static Object kitchenShelvesLeft(Object items) {
        return leftTotals(items, "أرفف", "مرتبة",
                "shelves", "sorted")[0];
    }
    public static Object kitchenShelfPercent(Object items) {
        long[] t = leftTotals(items, "أرفف", "مرتبة",
                "shelves", "sorted");
        return percent(t[1], t[2]);
    }
    public static Object embroideryThreadsMissing(Object items) {
        return leftTotals(items, "عدد", "متوفر",
                "count", "available")[0];
    }
    public static Object embroideryStockPercent(Object items) {
        long[] t = leftTotals(items, "عدد", "متوفر",
                "count", "available");
        return percent(t[1], t[2]);
    }
    public static Object dictationWordsLeft(Object items) {
        return leftTotals(items, "كلمات", "أتقنت",
                "words", "mastered")[0];
    }
    public static Object dictationPercent(Object items) {
        long[] t = leftTotals(items, "كلمات", "أتقنت",
                "words", "mastered");
        return percent(t[1], t[2]);
    }
    public static Object musicDiscsLeft(Object items) {
        return leftTotals(items, "أقراص", "مرتبة",
                "discs", "sorted")[0];
    }
    public static Object musicDiscPercent(Object items) {
        long[] t = leftTotals(items, "أقراص", "مرتبة",
                "discs", "sorted");
        return percent(t[1], t[2]);
    }
    public static Object photoItemsMissing(Object items) {
        return leftTotals(items, "عدد", "جاهز",
                "count", "ready")[0];
    }
    public static Object photoKitPercent(Object items) {
        long[] t = leftTotals(items, "عدد", "جاهز",
                "count", "ready");
        return percent(t[1], t[2]);
    }
    public static Object fireExtinguishersOverdue(Object items) {
        long count = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"أيام_باقية", "days_left", "30"},
                        {"تم", "done", "false"}}))
            if ((int) num(r.get("أيام_باقية")) < 0
                    && !truthy(r.get("تم"))) count++;
        return count;
    }
    public static Object fireExtinguisherNext(Object items) {
        long best = Long.MAX_VALUE;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"أيام_باقية", "days_left", "30"},
                        {"تم", "done", "false"}}))
            if (!truthy(r.get("تم")))
                best = Math.min(best,
                        (int) num(r.get("أيام_باقية")));
        return best == Long.MAX_VALUE ? -1L : best;
    }
    public static Object androidBfComponents() {
        List<Object> out = new ArrayList<>();
        String[] names = {
            "رسم_نفقات_مقهى_أسبوعية",
            "رسم_خطة_مراجعة_دروس_شهرية",
            "رسم_مؤشر_هدوء_مسائي",
            "رسم_تمارين_صباح_مساء_دقائق",
            "منتقي_ارتفاع_شريط_بحث",
            "منتقي_سمك_خط_فاصل_قائمة",
            "منتقي_مسافة_بطاقات_أفقية",
            "منتقي_حجم_أيقونة_زر_دائري",
            "حقل_رمز_استوديو_تصميم",
            "حقل_ارتفاع_مكتب_يدوي",
            "بطاقة_حصص_تايكوندو_هادية",
            "لوحة_تجهيز_حقيبة_سباحة",
            "بطاقة_استئجار_خيمة_شاطئ",
            "لوحة_تنظيم_أرفف_مطبخ",
            "بطاقة_دروس_بيانو_أطفال",
            "لوحة_جرد_خيوط_تطريز",
            "بطاقة_ورش_نجارة_هادية",
            "لوحة_متابعة_تدريب_إملاء",
            "بطاقة_تأجير_قاعة_محاضرات_صغيرة",
            "لوحة_ترتيب_أقراص_موسيقى",
            "بطاقة_رحلة_يخت_نهري",
            "لوحة_تجهيز_عدة_تصوير_خارجي",
            "بطاقة_حجز_ملعب_اسكواش",
            "لوحة_فحص_طفايات_حريق"};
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
    private static List<Map<String, Object>> validateCafeSpending(
            Object value) {
        List<Map<String, Object>> words = namedItems(value, 2, 12,
                "رسم_نفقات_مقهى_أسبوعية", new String[][]{
                {"مبلغ", "amount", "0"}});
        double total = num(cafeSpendingTotal(words));
        if (total <= 0)
            throw new RuntimeException(
                    "نفقات المقهى لازم إجمالي موجب");
        List<Map<String, Object>> out = new ArrayList<>();
        double cumulative = 0;
        for (Map<String, Object> r : words) {
            double count = num(r.get("مبلغ"));
            if (count < 0)
                throw new RuntimeException(
                        "مبلغ بند المقهى ماينفعش سالباً");
            cumulative += count;
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("مبلغ", norm(count));
            e.put("إجمالي", norm(total));
            e.put("نسبة", cafeShare(count, total));
            e.put("تراكمي", cafeShare(cumulative, total));
            e.put("وصف", cafeSpendingLabel(count, total));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateLessonReview(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 10,
                "رسم_خطة_مراجعة_دروس_شهرية", new String[][]{
                {"هدف", "goal", "0"},
                {"أنجز", "done", "0"}})) {
            double goal = num(r.get("هدف"));
            double done = num(r.get("أنجز"));
            if (goal < 0 || done < 0)
                throw new RuntimeException(
                        "قيم خطة المراجعة وإنجازها ماينفعش تكون سالبة");
            if (goal == 0 && done == 0)
                throw new RuntimeException(
                        "عنصر مراجعة الدروس لازم قيمة موجبة على الأقل");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("هدف", norm(goal));
            e.put("أنجز", norm(done));
            e.put("فرق", lessonReviewDiff(goal, done));
            e.put("نسبة_انحراف", lessonReviewPercent(goal, done));
            e.put("اتجاه", lessonReviewDirection(goal, done));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateCalm(
            Object value) {
        List<Map<String, Object>> words = namedItems(value, 2, 12,
                "رسم_مؤشر_هدوء_مسائي", new String[][]{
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
            e.put("تغير_عن_أول", calmGain(first, index));
            e.put("مستوى", calmLevel(index));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateExercise(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 10,
                "رسم_تمارين_صباح_مساء_دقائق", new String[][]{
                {"صباح", "morning", "0"},
                {"مساء", "evening", "0"}})) {
            double morning = num(r.get("صباح"));
            double evening = num(r.get("مساء"));
            if (morning < 0 || evening < 0)
                throw new RuntimeException(
                        "دقائق تمارين الصباح والمساء ماينفعش تكون سالبة");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("صباح", norm(morning));
            e.put("مساء", norm(evening));
            e.put("مجموع", exerciseDayTotal(morning, evening));
            e.put("حصة_صباح", exerciseMorningShare(morning, evening));
            e.put("حالة", exerciseDayState(morning, evening));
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
    private static List<Map<String, Object>> validateSwimBag(
            Object value) {
        return validateProgress(value, "لوحة_تجهيز_حقيبة_سباحة",
                "عدد", "جاهز", "count", "ready", "5",
                "عدد أغراض السباحة لازم موجب والجاهز بين صفر والعدد");
    }
    private static List<Map<String, Object>> validateKitchenShelf(
            Object value) {
        return validateProgress(value, "لوحة_تنظيم_أرفف_مطبخ",
                "أرفف", "مرتبة", "shelves", "sorted", "6",
                "أرفف المطبخ لازم موجبة والمرتبة بين صفر وعددها");
    }
    private static List<Map<String, Object>> validateEmbroidery(
            Object value) {
        return validateProgress(value, "لوحة_جرد_خيوط_تطريز",
                "عدد", "متوفر", "count", "available", "10",
                "عدد خيوط التطريز لازم موجب والمتوفر بين صفر والعدد");
    }
    private static List<Map<String, Object>> validateDictation(
            Object value) {
        return validateProgress(value, "لوحة_متابعة_تدريب_إملاء",
                "كلمات", "أتقنت", "words", "mastered", "24",
                "كلمات الإملاء لازم موجبة والمتقنة بين صفر وعددها");
    }
    private static List<Map<String, Object>> validateMusicDisc(
            Object value) {
        return validateProgress(value, "لوحة_ترتيب_أقراص_موسيقى",
                "أقراص", "مرتبة", "discs", "sorted", "20",
                "أقراص الموسيقى لازم موجبة والمرتبة بين صفر وعددها");
    }
    private static List<Map<String, Object>> validatePhotoKit(
            Object value) {
        return validateProgress(value, "لوحة_تجهيز_عدة_تصوير_خارجي",
                "عدد", "جاهز", "count", "ready", "8",
                "عدد أغراض التصوير لازم موجب والجاهز بين صفر والعدد");
    }
    private static List<Map<String, Object>> validateFireExtinguisher(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 24,
                "لوحة_فحص_طفايات_حريق", new String[][]{
                {"أيام_باقية", "days_left", "90"},
                {"تم", "done", "false"}})) {
            int days = (int) num(r.get("أيام_باقية"));
            if (days < -365 || days > 730)
                throw new RuntimeException(
                        "أيام فحص الطفايات لازم -365..730");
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
    public static Object cafeSpendingChart(ViewGroup parent,
                                                Object... args) {
        return chart(parent, args, "رسم_نفقات_مقهى_أسبوعية",
                "schedule", "نفقات المقهى الأسبوعية", 260,
                SahlWaveBF::validateCafeSpending,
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
    public static Object cafeSpendingValue(Object view) {
        return chartValue(view, "رسم_نفقات_مقهى_أسبوعية",
                "قيمة_نفقات_مقهى");
    }
    public static Object updateCafeSpending(Object view,
                                               Object data) {
        return chartUpdate(view, data, "رسم_نفقات_مقهى_أسبوعية",
                "حدث_نفقات_مقهى", SahlWaveBF::validateCafeSpending);
    }
    public static Object cafeSpendingBiggest(Object view) {
        return chartMetric(view, "رسم_نفقات_مقهى_أسبوعية",
                "أكبر_بند_مقهى", "نسبة", false);
    }

    public static Object lessonReviewChart(ViewGroup parent,
                                            Object... args) {
        return chart(parent, args, "رسم_خطة_مراجعة_دروس_شهرية",
                "arrow_upward", "خطة مراجعة الدروس الشهرية", 260,
                SahlWaveBF::validateLessonReview,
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
    public static Object lessonReviewValue(Object view) {
        return chartValue(view, "رسم_خطة_مراجعة_دروس_شهرية",
                "قيمة_مراجعة_دروس");
    }
    public static Object updateLessonReview(Object view, Object data) {
        return chartUpdate(view, data, "رسم_خطة_مراجعة_دروس_شهرية",
                "حدث_مراجعة_دروس", SahlWaveBF::validateLessonReview);
    }
    public static Object lessonReviewBest(Object view) {
        return chartMetric(view, "رسم_خطة_مراجعة_دروس_شهرية",
                "أكبر_فرق_مراجعة", "فرق", false);
    }

    public static Object eveningCalmChart(ViewGroup parent,
                                                Object... args) {
        return chart(parent, args, "رسم_مؤشر_هدوء_مسائي",
                "bolt", "مؤشر الهدوء المسائي", 260,
                SahlWaveBF::validateCalm,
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
        return chartValue(view, "رسم_مؤشر_هدوء_مسائي",
                "قيمة_مؤشر_هدوء");
    }
    public static Object updateEveningCalm(Object view, Object data) {
        return chartUpdate(view, data, "رسم_مؤشر_هدوء_مسائي",
                "حدث_مؤشر_هدوء", SahlWaveBF::validateCalm);
    }
    public static Object eveningCalmTop(Object view) {
        return chartMetric(view, "رسم_مؤشر_هدوء_مسائي",
                "أعلى_مؤشر_هدوء", "مؤشر", false);
    }

    public static Object exerciseMinutesChart(ViewGroup parent,
                                            Object... args) {
        return chart(parent, args, "رسم_تمارين_صباح_مساء_دقائق",
                "favorite", "تمارين الصباح والمساء بالدقائق", 260,
                SahlWaveBF::validateExercise,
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
    public static Object exerciseMinutesValue(Object view) {
        return chartValue(view, "رسم_تمارين_صباح_مساء_دقائق",
                "قيمة_تمارين_يوم");
    }
    public static Object updateExerciseMinutes(Object view, Object data) {
        return chartUpdate(view, data, "رسم_تمارين_صباح_مساء_دقائق",
                "حدث_تمارين_يوم", SahlWaveBF::validateExercise);
    }
    public static Object exercisePeakDay(Object view) {
        return chartMetric(view, "رسم_تمارين_صباح_مساء_دقائق",
                "أعلى_تمارين_يوم", "مجموع", false);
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
    public static Object searchBarHeightPicker(ViewGroup parent,
                                               Object... args) {
        return optionPicker(parent, args, "منتقي_ارتفاع_شريط_بحث",
                "tune", SEARCH_BAR_HEIGHTS);
    }
    public static Object searchBarHeightValue(Object view) {
        return optionValue(view, "منتقي_ارتفاع_شريط_بحث",
                "قيمة_ارتفاع_بحث");
    }
    public static Object setSearchBarHeight(Object view,
                                            Object value) {
        return setOption(view, "منتقي_ارتفاع_شريط_بحث",
                "عين_ارتفاع_بحث", SEARCH_BAR_HEIGHTS, value);
    }
    public static Object searchBarHeightOf(Object view) {
        return searchBarHeightDp(searchBarHeightValue(view));
    }
    public static Object dividerThicknessPicker(ViewGroup parent,
                                            Object... args) {
        return optionPicker(parent, args, "منتقي_سمك_خط_فاصل_قائمة",
                "menu", DIVIDER_THICKNESSES);
    }
    public static Object dividerThicknessValue(Object view) {
        return optionValue(view, "منتقي_سمك_خط_فاصل_قائمة",
                "قيمة_سمك_فاصل");
    }
    public static Object setDividerThickness(Object view, Object value) {
        return setOption(view, "منتقي_سمك_خط_فاصل_قائمة",
                "عين_سمك_فاصل", DIVIDER_THICKNESSES, value);
    }
    public static Object dividerThicknessOf(Object view) {
        return dividerThicknessDp(dividerThicknessValue(view));
    }
    public static Object cardRowGapPicker(ViewGroup parent,
                                           Object... args) {
        return optionPicker(parent, args, "منتقي_مسافة_بطاقات_أفقية",
                "apps", CARD_ROW_GAPS);
    }
    public static Object cardRowGapValue(Object view) {
        return optionValue(view, "منتقي_مسافة_بطاقات_أفقية",
                "قيمة_مسافة_بطاقات");
    }
    public static Object setCardRowGap(Object view, Object value) {
        return setOption(view, "منتقي_مسافة_بطاقات_أفقية",
                "عين_مسافة_بطاقات", CARD_ROW_GAPS, value);
    }
    public static Object cardRowGapOf(Object view) {
        return cardRowGapDp(cardRowGapValue(view));
    }
    public static Object roundButtonIconPicker(ViewGroup parent,
                                             Object... args) {
        return optionPicker(parent, args, "منتقي_حجم_أيقونة_زر_دائري",
                "menu", ROUND_BUTTON_ICON_SIZES);
    }
    public static Object roundButtonIconValue(Object view) {
        return optionValue(view, "منتقي_حجم_أيقونة_زر_دائري",
                "قيمة_أيقونة_زر");
    }
    public static Object setRoundButtonIcon(Object view, Object value) {
        return setOption(view, "منتقي_حجم_أيقونة_زر_دائري",
                "عين_أيقونة_زر", ROUND_BUTTON_ICON_SIZES, value);
    }
    public static Object roundButtonIconOf(Object view) {
        return roundButtonIconDp(roundButtonIconValue(view));
    }

    // ---------------- حقول ----------------
    public static Object designStudioCodeInput(ViewGroup parent,
                                             Object... args) {
        String kind = "حقل_رمز_استوديو_تصميم";
        arity(args, 1, 3, kind);
        Object[] cb = new Object[1];
        Object[] rest = splitCb(args, cb);
        String title = text(rest[0]);
        String raw = rest.length > 1 && rest[1] != null
                ? text(rest[1]) : "";
        String value = raw.isEmpty() ? ""
                : text(normalizeDesignStudioCode(raw));
        if (!raw.isEmpty() && value.isEmpty())
            throw new RuntimeException(
                    "رمز الاستوديو لازم بصيغة AB1234");
        LinearLayout box = card(parent, false, kind, "star", title);
        Map<String, Object> m = state(box);
        m.put("value", value);
        m.put("__cb", cb[0]);
        Context c = parent.getContext();
        EditText input = styledInput(c, value, "AB1234",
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
                    : text(normalizeDesignStudioCode(typed));
            if (!typed.isEmpty() && normalized.isEmpty()) {
                status.setText("الصيغة لازم AB1234");
                return;
            }
            setValue(m, "value", normalized);
        });
        return box;
    }
    public static Object designStudioCodeValue(Object view) {
        return handle(view, "حقل_رمز_استوديو_تصميم",
                "قيمة_رمز_استوديو").get("value");
    }
    public static Object setDesignStudioCode(Object view, Object value) {
        Map<String, Object> m = handle(view, "حقل_رمز_استوديو_تصميم",
                "عين_رمز_استوديو");
        String raw = text(value);
        String normalized = raw.isEmpty() ? ""
                : text(normalizeDesignStudioCode(raw));
        if (!raw.isEmpty() && normalized.isEmpty())
            throw new RuntimeException(
                    "رمز الاستوديو لازم بصيغة AB1234");
        setValue(m, "value", normalized);
        return normalized;
    }
    public static Object designStudioCodeValid(Object view) {
        return isValidDesignStudioCode(designStudioCodeValue(view));
    }
    private static Object parseDeskHeight(Object value) {
        if (value == null || text(value).trim().isEmpty())
            return null;
        String s = arabicDigits(text(value).trim());
        if (!s.matches("\\d+(\\.\\d+)?"))
            throw new RuntimeException(
                    "ارتفاع المكتب لازم رقماً بين 50 و140");
        double v = num(value);
        if (v < 50 || v > 140)
            throw new RuntimeException(
                    "ارتفاع المكتب اليدوي لازم 50..140");
        return norm(v);
    }
    private static Map<String, Object> deskHeightDict(Object v) {
        Map<String, Object> out = new LinkedHashMap<>();
        if (v == null) {
            out.put("قيمة", null);
            out.put("وصف", "غير محسوبة");
            out.put("باقي", null);
            out.put("مدخلة", false);
        } else {
            out.put("قيمة", v);
            out.put("وصف", deskHeightLabel(v));
            out.put("باقي", deskHeightLeft(v));
            out.put("مدخلة", true);
        }
        return out;
    }
    public static Object deskHeightInput(ViewGroup parent,
                                              Object... args) {
        String kind = "حقل_ارتفاع_مكتب_يدوي";
        arity(args, 1, 3, kind);
        Object[] cb = new Object[1];
        Object[] rest = splitCb(args, cb);
        String title = text(rest[0]);
        Object value = rest.length > 1
                ? parseDeskHeight(rest[1]) : null;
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
                + text(deskHeightDict(value).get("وصف"))
                + " — طول يدوي، مش قياس طبي", 13f,
                SahlUI.TEXT_DIM, false);
        content.addView(status, SahlUI.lp(content, 2));
        m.put("__redraw", (Runnable) () -> {
            Object v = m.get("value");
            String s = v == null ? "" : text(v);
            if (!input.getText().toString().equals(s))
                input.setText(s);
            status.setText("الوصف: "
                    + text(deskHeightDict(v).get("وصف"))
                    + " — طول يدوي، مش قياس طبي");
        });
        actionButton(content, "تأكيد الطول", true, () -> {
            try {
                Object parsed = parseDeskHeight(
                        input.getText().toString());
                Object old = m.get("value");
                if (old == null ? parsed != null
                        : !old.equals(parsed)) {
                    m.put("value", parsed);
                    redraw(m);
                    fire(m, deskHeightDict(parsed));
                }
            } catch (RuntimeException e) {
                status.setText(e.getMessage());
            }
        });
        return box;
    }
    public static Object deskHeightValue(Object view) {
        return deskHeightDict(handle(view, "حقل_ارتفاع_مكتب_يدوي",
                "قيمة_ارتفاع_مكتب").get("value"));
    }
    public static Object setDeskHeight(Object view, Object value) {
        Map<String, Object> m = handle(view, "حقل_ارتفاع_مكتب_يدوي",
                "عين_ارتفاع_مكتب");
        Object parsed = parseDeskHeight(value);
        Object old = m.get("value");
        if (old == null ? parsed != null : !old.equals(parsed)) {
            m.put("value", parsed);
            redraw(m);
            fire(m, deskHeightDict(parsed));
        }
        return deskHeightDict(parsed);
    }
    public static Object deskHeightLabelOf(Object view) {
        return deskHeightValue(view) instanceof Map
                ? ((Map<?, ?>) deskHeightValue(view)).get("وصف")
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


    public static Object swimBagBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_تجهيز_حقيبة_سباحة",
                "apps", "تجهيز حقيبة سباحة",
                SahlWaveBF::validateSwimBag,
                items -> "ناقص: " + text(swimItemsMissing(items)) + " غرض — جاهز " + text(swimBagPercent(items)) + "%",
                item -> text(item.get("جاهز")) + "/" + text(item.get("عدد")),
                "جهز غرض",
                item -> item.put("جاهز", (long) Math.min(
                        (int) num(item.get("عدد")),
                        (int) num(item.get("جاهز")) + 1)));
    }
    public static Object swimBagValue(Object view) {
        return boardValue(view, "لوحة_تجهيز_حقيبة_سباحة", "قيمة_حقيبة_سباحة");
    }
    public static Object prepareSwimItem(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_تجهيز_حقيبة_سباحة", "جهز_غرض_سباحة",
                "جاهز", "عدد", SahlWaveBF::validateSwimBag);
    }
    public static Object swimBagMissingOf(Object view) {
        return swimItemsMissing(chartRows(handle(view,
                "لوحة_تجهيز_حقيبة_سباحة", "ناقص_حقيبة_سباحة_لوحة")));
    }

    public static Object kitchenShelfBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_تنظيم_أرفف_مطبخ",
                "home", "تنظيم أرفف مطبخ",
                SahlWaveBF::validateKitchenShelf,
                items -> "باقي: " + text(kitchenShelvesLeft(items)) + " رف — مرتب " + text(kitchenShelfPercent(items)) + "%",
                item -> text(item.get("مرتبة")) + "/" + text(item.get("أرفف")),
                "رتب رف",
                item -> item.put("مرتبة", (long) Math.min(
                        (int) num(item.get("أرفف")),
                        (int) num(item.get("مرتبة")) + 1)));
    }
    public static Object kitchenShelfValue(Object view) {
        return boardValue(view, "لوحة_تنظيم_أرفف_مطبخ", "قيمة_أرفف_مطبخ");
    }
    public static Object sortKitchenShelf(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_تنظيم_أرفف_مطبخ", "رتب_رف_مطبخ",
                "مرتبة", "أرفف", SahlWaveBF::validateKitchenShelf);
    }
    public static Object kitchenShelfLeftOf(Object view) {
        return kitchenShelvesLeft(chartRows(handle(view,
                "لوحة_تنظيم_أرفف_مطبخ", "باقي_أرفف_لوحة")));
    }

    public static Object embroideryThreadBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_جرد_خيوط_تطريز",
                "edit", "جرد خيوط تطريز",
                SahlWaveBF::validateEmbroidery,
                items -> "ناقص: " + text(embroideryThreadsMissing(items)) + " خيط — متوفر " + text(embroideryStockPercent(items)) + "%",
                item -> text(item.get("متوفر")) + "/" + text(item.get("عدد")),
                "وفر خيط",
                item -> item.put("متوفر", (long) Math.min(
                        (int) num(item.get("عدد")),
                        (int) num(item.get("متوفر")) + 1)));
    }
    public static Object embroideryValue(Object view) {
        return boardValue(view, "لوحة_جرد_خيوط_تطريز", "قيمة_خيوط_تطريز");
    }
    public static Object stockEmbroideryThread(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_جرد_خيوط_تطريز", "وفر_خيط_تطريز",
                "متوفر", "عدد", SahlWaveBF::validateEmbroidery);
    }
    public static Object embroideryMissingOf(Object view) {
        return embroideryThreadsMissing(chartRows(handle(view,
                "لوحة_جرد_خيوط_تطريز", "ناقص_خيوط_تطريز_لوحة")));
    }

    public static Object dictationBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_متابعة_تدريب_إملاء",
                "apps", "متابعة تدريب إملاء",
                SahlWaveBF::validateDictation,
                items -> "باقي: " + text(dictationWordsLeft(items)) + " كلمة — أتقنت " + text(dictationPercent(items)) + "%",
                item -> text(item.get("أتقنت")) + "/" + text(item.get("كلمات")),
                "احفظ صف",
                item -> item.put("أتقنت", (long) Math.min(
                        (int) num(item.get("كلمات")),
                        (int) num(item.get("أتقنت")) + 1)));
    }
    public static Object dictationValue(Object view) {
        return boardValue(view, "لوحة_متابعة_تدريب_إملاء", "قيمة_تدريب_إملاء");
    }
    public static Object advanceDictationWord(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_متابعة_تدريب_إملاء", "تقدم_كلمة_إملاء",
                "أتقنت", "كلمات", SahlWaveBF::validateDictation);
    }
    public static Object dictationLeftOf(Object view) {
        return dictationWordsLeft(chartRows(handle(view,
                "لوحة_متابعة_تدريب_إملاء", "باقي_كلمات_إملاء_لوحة")));
    }

    public static Object musicDiscBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_ترتيب_أقراص_موسيقى",
                "favorite", "ترتيب أقراص موسيقى",
                SahlWaveBF::validateMusicDisc,
                items -> "باقي: " + text(musicDiscsLeft(items)) + " قرص — مرتب " + text(musicDiscPercent(items)) + "%",
                item -> text(item.get("مرتبة")) + "/" + text(item.get("أقراص")),
                "رتب قرص",
                item -> item.put("مرتبة", (long) Math.min(
                        (int) num(item.get("أقراص")),
                        (int) num(item.get("مرتبة")) + 1)));
    }
    public static Object musicDiscValue(Object view) {
        return boardValue(view, "لوحة_ترتيب_أقراص_موسيقى", "قيمة_أقراص_موسيقى");
    }
    public static Object sortMusicDisc(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_ترتيب_أقراص_موسيقى", "رتب_قرص_موسيقى",
                "مرتبة", "أقراص", SahlWaveBF::validateMusicDisc);
    }
    public static Object musicDiscLeftOf(Object view) {
        return musicDiscsLeft(chartRows(handle(view,
                "لوحة_ترتيب_أقراص_موسيقى", "باقي_أقراص_لوحة")));
    }

    public static Object outdoorPhotoKitBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_تجهيز_عدة_تصوير_خارجي",
                "bolt", "تجهيز عدة تصوير خارجي",
                SahlWaveBF::validatePhotoKit,
                items -> "ناقص: " + text(photoItemsMissing(items)) + " غرض — جاهز " + text(photoKitPercent(items)) + "%",
                item -> text(item.get("جاهز")) + "/" + text(item.get("عدد")),
                "جهز غرض",
                item -> item.put("جاهز", (long) Math.min(
                        (int) num(item.get("عدد")),
                        (int) num(item.get("جاهز")) + 1)));
    }
    public static Object photoKitValue(Object view) {
        return boardValue(view, "لوحة_تجهيز_عدة_تصوير_خارجي", "قيمة_عدة_تصوير");
    }
    public static Object preparePhotoItem(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_تجهيز_عدة_تصوير_خارجي", "جهز_غرض_تصوير",
                "جاهز", "عدد", SahlWaveBF::validatePhotoKit);
    }
    public static Object photoKitMissingOf(Object view) {
        return photoItemsMissing(chartRows(handle(view,
                "لوحة_تجهيز_عدة_تصوير_خارجي", "ناقص_عدة_تصوير_لوحة")));
    }

    public static Object fireExtinguisherBoard(ViewGroup parent,
                                            Object... args) {
        return board(parent, args, "لوحة_فحص_طفايات_حريق",
                "build", "فحص طفايات حريق",
                SahlWaveBF::validateFireExtinguisher,
                items -> "متأخرة: "
                        + text(fireExtinguishersOverdue(items))
                        + " — الأقرب بعد "
                        + text(fireExtinguisherNext(items)) + " يوم",
                item -> truthy(item.get("تم")) ? "تم"
                        : "باقي " + text(item.get("أيام_باقية"))
                                + " يوم",
                "بدل حالة",
                item -> item.put("تم", !truthy(item.get("تم"))));
    }
    public static Object fireExtinguisherValue(Object view) {
        return boardValue(view, "لوحة_فحص_طفايات_حريق",
                "قيمة_لوحة_طفايات");
    }
    public static Object toggleFireExtinguisherDone(Object view,
                                             Object itemName) {
        return boardToggle(view, itemName,
                "لوحة_فحص_طفايات_حريق", "بدل_تم_فحص_طفاية",
                SahlWaveBF::validateFireExtinguisher);
    }
    public static Object fireExtinguisherOverdueOf(Object view) {
        return fireExtinguishersOverdue(chartRows(handle(view,
                "لوحة_فحص_طفايات_حريق",
                "متأخرات_فحص_طفايات_لوحة")));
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
            case "بطاقة_حصص_تايكوندو_هادية":
                if (num(s.get("دروس")) <= 0)
                    throw new RuntimeException(
                            "حصص التايكوندو لازم تكون موجبة");
                if (num(s.get("حضر")) < 0
                        || num(s.get("حضر")) > num(s.get("دروس")))
                    throw new RuntimeException(
                            "حصص التايكوندو المحضورة لازم بين صفر والكل");
                if (num(s.get("سعر")) < 0)
                    throw new RuntimeException(
                            "سعر حصص التايكوندو ماينفعش سالباً");
                break;
            case "بطاقة_استئجار_خيمة_شاطئ":
                if (num(s.get("ساعات")) < 1
                        || num(s.get("ساعات")) > 24)
                    throw new RuntimeException(
                            "ساعات استئجار الخيمة لازم 1..24");
                if (num(s.get("سعر_ساعة")) < 0
                        || num(s.get("خيام")) <= 0)
                    throw new RuntimeException(
                            "سعر ساعة الخيمة وعدد الخيام لازم موجبين");
                break;
            case "بطاقة_دروس_بيانو_أطفال":
                if (num(s.get("حصص")) <= 0)
                    throw new RuntimeException(
                            "دروس البيانو لازم تكون موجبة");
                if (num(s.get("حضر")) < 0
                        || num(s.get("حضر"))
                                > num(s.get("حصص")))
                    throw new RuntimeException(
                            "دروس البيانو المحضورة لازم بين صفر والكل");
                if (num(s.get("سعر")) < 0)
                    throw new RuntimeException(
                            "سعر دروس البيانو ماينفعش سالباً");
                break;
            case "بطاقة_ورش_نجارة_هادية":
                if (num(s.get("حصص")) <= 0)
                    throw new RuntimeException(
                            "ورش النجارة لازم تكون موجبة");
                if (num(s.get("حضر")) < 0
                        || num(s.get("حضر"))
                                > num(s.get("حصص")))
                    throw new RuntimeException(
                            "ورش النجارة المحضورة لازم بين صفر والكل");
                if (num(s.get("سعر")) < 0)
                    throw new RuntimeException(
                            "سعر ورش النجارة ماينفعش سالباً");
                break;
            case "بطاقة_تأجير_قاعة_محاضرات_صغيرة":
                if (num(s.get("مقاعد")) < 1
                        || num(s.get("مقاعد")) > 40)
                    throw new RuntimeException(
                            "مقاعد قاعة المحاضرات لازم 1..40");
                if (num(s.get("سعر_مقعد")) < 0)
                    throw new RuntimeException(
                            "سعر مقعد قاعة المحاضرات ماينفعش سالباً");
                if (num(s.get("عربون")) < 0
                        || num(s.get("عربون")) > num(
                                lectureHallTotal(
                                        s.get("مقاعد"),
                                        s.get("سعر_مقعد"))))
                    throw new RuntimeException(
                            "عربون قاعة المحاضرات لازم بين صفر والإجمالي");
                break;
            case "بطاقة_رحلة_يخت_نهري":
                if (num(s.get("ركاب")) < 1
                        || num(s.get("ركاب")) > 60)
                    throw new RuntimeException(
                            "ركاب رحلة اليخت لازم 1..60");
                if (num(s.get("سعر_راكب")) < 0
                        || num(s.get("وجبات")) < 0
                        || num(s.get("سعر_وجبة")) < 0)
                    throw new RuntimeException(
                            "أسعار رحلة اليخت ووجباتها ماينفعش سالبة");
                break;
            case "بطاقة_حجز_ملعب_اسكواش":
                if (num(s.get("ساعات")) < 1
                        || num(s.get("ساعات")) > 12)
                    throw new RuntimeException(
                            "ساعات حجز الاسكواش لازم 1..12");
                if (num(s.get("سعر_ساعة")) < 0
                        || num(s.get("ملاعب")) <= 0)
                    throw new RuntimeException(
                            "سعر ساعة الاسكواش وعدد الملاعب لازم موجبين");
                break;
            default:
                break;
        }
    }

    private static Map<String, Object> taekwondoValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("دروس", (long) (int) num(s.get("دروس")));
        out.put("حضر", (long) (int) num(s.get("حضر")));
        out.put("باقية", taekwondoSessionsLeft(s.get("دروس"),
                s.get("حضر")));
        out.put("سعر_حصة", taekwondoSessionPrice(s.get("سعر"),
                s.get("دروس")));
        out.put("نسبة", percent(num(s.get("حضر")),
                num(s.get("دروس"))));
        return out;
    }
    public static Object taekwondoCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_حصص_تايكوندو_هادية",
                "edit",
                new String[]{"دروس", "حضر", "سعر"},
                new Object[]{10L, 0L, 0L},
                SahlWaveBF::taekwondoValueOf,
                (s, v) -> new String[]{
                    "حضر " + text(v.get("حضر")) + " من "
                            + text(v.get("دروس")) + " لقاء",
                    "باقي " + text(v.get("باقية"))
                            + " درس — سعر الدرس "
                            + text(v.get("سعر_حصة")) + " ج.م"},
                "نسبة", "احضر حصة تايكوندو",
                incrementField("حضر", "دروس"), false);
    }
    public static Object taekwondoValue(Object view) {
        return taekwondoValueOf(cardState(handle(view,
                "بطاقة_حصص_تايكوندو_هادية", "قيمة_حصص_تايكوندو")));
    }
    public static Object attendTaekwondo(Object view) {
        return cardAct(view, "بطاقة_حصص_تايكوندو_هادية",
                "احضر_حصة_تايكوندو", SahlWaveBF::taekwondoValueOf,
                incrementField("حضر", "دروس"), false);
    }
    public static Object taekwondoLeftOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_حصص_تايكوندو_هادية", "باقي_حصص_تايكوندو_بطاقة"));
        return taekwondoSessionsLeft(s.get("دروس"), s.get("حضر"));
    }

    private static Map<String, Object> beachTentValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("ساعات", (long) (int) num(s.get("ساعات")));
        out.put("خيام", (long) (int) num(s.get("خيام")));
        out.put("إجمالي", beachTentTotal(s.get("ساعات"),
                s.get("سعر_ساعة"), s.get("خيام")));
        out.put("نصيب_خيمة", beachTentShare(s.get("ساعات"),
                s.get("سعر_ساعة"), s.get("خيام")));
        out.put("جاهز", truthy(s.get("جاهز")));
        return out;
    }
    public static Object beachTentCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_استئجار_خيمة_شاطئ",
                "bolt",
                new String[]{"ساعات", "سعر_ساعة", "خيام", "جاهز"},
                new Object[]{2L, 0L, 1L, false},
                SahlWaveBF::beachTentValueOf,
                (s, v) -> new String[]{
                    text(v.get("خيام")) + " طقم لمدة "
                            + text(v.get("ساعات")) + " ساعة",
                    "الإجمالي " + text(v.get("إجمالي"))
                            + " ج.م — نصيب الطقم "
                            + text(v.get("نصيب_خيمة")) + " ج.م",
                    truthy(v.get("جاهز")) ? "جاهز" : "مش جاهز"},
                null, "بدل جاهزية الخيمة",
                toggleField("جاهز"), true);
    }
    public static Object beachTentValue(Object view) {
        return beachTentValueOf(cardState(handle(view,
                "بطاقة_استئجار_خيمة_شاطئ", "قيمة_خيمة_شاطئ")));
    }
    public static Object toggleBeachTentReady(Object view) {
        return cardAct(view, "بطاقة_استئجار_خيمة_شاطئ",
                "بدل_جاهزية_خيمة", SahlWaveBF::beachTentValueOf,
                toggleField("جاهز"), true);
    }
    public static Object beachTentTotalOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_استئجار_خيمة_شاطئ", "إجمالي_خيمة_بطاقة"));
        return beachTentTotal(s.get("ساعات"), s.get("سعر_ساعة"),
                s.get("خيام"));
    }

    private static Map<String, Object> pianoValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("حصص", (long) (int) num(s.get("حصص")));
        out.put("حضر", (long) (int) num(s.get("حضر")));
        out.put("باقية", pianoLeft(s.get("حصص"),
                s.get("حضر")));
        out.put("سعر_الدرس", pianoPrice(s.get("سعر"),
                s.get("حصص")));
        out.put("نسبة", percent(num(s.get("حضر")),
                num(s.get("حصص"))));
        return out;
    }
    public static Object pianoLessonsCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_دروس_بيانو_أطفال",
                "apps",
                new String[]{"حصص", "حضر", "سعر"},
                new Object[]{24L, 0L, 0L},
                SahlWaveBF::pianoValueOf,
                (s, v) -> new String[]{
                    "حضر " + text(v.get("حضر")) + " من "
                            + text(v.get("حصص")) + " حصة",
                    "باقي " + text(v.get("باقية"))
                            + " حصة — سعر الحصة "
                            + text(v.get("سعر_الدرس")) + " ج.م"},
                "نسبة", "احضر درس بيانو",
                incrementField("حضر", "حصص"), false);
    }
    public static Object pianoValue(Object view) {
        return pianoValueOf(cardState(handle(view,
                "بطاقة_دروس_بيانو_أطفال", "قيمة_دروس_بيانو")));
    }
    public static Object attendPianoLesson(Object view) {
        return cardAct(view, "بطاقة_دروس_بيانو_أطفال",
                "احضر_درس_بيانو", SahlWaveBF::pianoValueOf,
                incrementField("حضر", "حصص"), false);
    }
    public static Object pianoLeftOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_دروس_بيانو_أطفال",
                "باقي_دروس_بيانو_بطاقة"));
        return pianoLeft(s.get("حصص"), s.get("حضر"));
    }

    private static Map<String, Object> carpentryValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("حصص", (long) (int) num(s.get("حصص")));
        out.put("حضر", (long) (int) num(s.get("حضر")));
        out.put("باقية", carpentryWorkshopsLeft(s.get("حصص"),
                s.get("حضر")));
        out.put("سعر_ورشة_نجارة", carpentryWorkshopPrice(s.get("سعر"),
                s.get("حصص")));
        out.put("نسبة", percent(num(s.get("حضر")),
                num(s.get("حصص"))));
        return out;
    }
    public static Object carpentryWorkshopCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_ورش_نجارة_هادية",
                "apps",
                new String[]{"حصص", "حضر", "سعر"},
                new Object[]{20L, 0L, 0L},
                SahlWaveBF::carpentryValueOf,
                (s, v) -> new String[]{
                    "لعب " + text(v.get("حضر")) + " من "
                            + text(v.get("حصص")) + " مباراة",
                    "باقي " + text(v.get("باقية"))
                            + " حصة — سعر الحصة "
                            + text(v.get("سعر_ورشة_نجارة")) + " ج.م"},
                "نسبة", "احضر ورشة نجارة",
                incrementField("حضر", "حصص"), false);
    }
    public static Object carpentryValue(Object view) {
        return carpentryValueOf(cardState(handle(view,
                "بطاقة_ورش_نجارة_هادية", "قيمة_ورش_نجارة")));
    }
    public static Object attendCarpentryWorkshop(Object view) {
        return cardAct(view, "بطاقة_ورش_نجارة_هادية",
                "احضر_ورشة_نجارة", SahlWaveBF::carpentryValueOf,
                incrementField("حضر", "حصص"), false);
    }
    public static Object carpentryLeftOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_ورش_نجارة_هادية",
                "باقي_ورش_نجارة_بطاقة"));
        return carpentryWorkshopsLeft(s.get("حصص"), s.get("حضر"));
    }

    private static Map<String, Object> lectureHallValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("مقاعد", (long) (int) num(s.get("مقاعد")));
        out.put("إجمالي", lectureHallTotal(s.get("مقاعد"),
                s.get("سعر_مقعد")));
        out.put("عربون", norm(num(s.get("عربون"))));
        out.put("باقي", lectureHallBalance(s.get("مقاعد"),
                s.get("سعر_مقعد"), s.get("عربون")));
        out.put("نسبة_عربون", percent(num(s.get("عربون")),
                num(lectureHallTotal(s.get("مقاعد"),
                        s.get("سعر_مقعد")))));
        out.put("مؤكد", truthy(s.get("مؤكد")));
        return out;
    }
    public static Object lectureHallCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_تأجير_قاعة_محاضرات_صغيرة",
                "home",
                new String[]{"مقاعد", "سعر_مقعد", "عربون", "مؤكد"},
                new Object[]{4L, 0L, 0L, false},
                SahlWaveBF::lectureHallValueOf,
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
    public static Object lectureHallValue(Object view) {
        return lectureHallValueOf(cardState(handle(view,
                "بطاقة_تأجير_قاعة_محاضرات_صغيرة", "قيمة_قاعة_محاضرات")));
    }
    public static Object toggleLectureHallConfirm(Object view) {
        return cardAct(view, "بطاقة_تأجير_قاعة_محاضرات_صغيرة",
                "بدل_تأكيد_قاعة_محاضرات", SahlWaveBF::lectureHallValueOf,
                toggleField("مؤكد"), true);
    }
    public static Object lectureHallBalanceOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_تأجير_قاعة_محاضرات_صغيرة", "باقي_قاعة_محاضرات_بطاقة"));
        return lectureHallBalance(s.get("مقاعد"),
                s.get("سعر_مقعد"), s.get("عربون"));
    }

    private static Map<String, Object> riverYachtValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("ركاب", (long) (int) num(s.get("ركاب")));
        out.put("وجبات", (long) (int) num(s.get("وجبات")));
        out.put("إجمالي", riverYachtTotal(s.get("ركاب"),
                s.get("سعر_راكب"), s.get("وجبات"),
                s.get("سعر_وجبة")));
        out.put("نصيب_راكب", yachtPassengerShare(s.get("ركاب"),
                s.get("سعر_راكب"), s.get("وجبات"),
                s.get("سعر_وجبة")));
        out.put("جاهز", truthy(s.get("جاهز")));
        return out;
    }
    public static Object riverYachtCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_رحلة_يخت_نهري",
                "favorite",
                new String[]{"ركاب", "سعر_راكب", "وجبات",
                        "سعر_وجبة", "جاهز"},
                new Object[]{4L, 0L, 0L, 0L, false},
                SahlWaveBF::riverYachtValueOf,
                (s, v) -> new String[]{
                    text(v.get("ركاب")) + " راكب و"
                            + text(v.get("وجبات")) + " وجبة",
                    "الإجمالي " + text(v.get("إجمالي"))
                            + " ج.م — نصيب الراكب "
                            + text(v.get("نصيب_راكب")) + " ج.م",
                    truthy(v.get("جاهز")) ? "جاهز" : "مش جاهز"},
                null, "بدل جاهزية اليخت",
                toggleField("جاهز"), true);
    }
    public static Object riverYachtValue(Object view) {
        return riverYachtValueOf(cardState(handle(view,
                "بطاقة_رحلة_يخت_نهري", "قيمة_رحلة_يخت")));
    }
    public static Object toggleYachtReady(Object view) {
        return cardAct(view, "بطاقة_رحلة_يخت_نهري",
                "بدل_جاهزية_يخت", SahlWaveBF::riverYachtValueOf,
                toggleField("جاهز"), true);
    }
    public static Object riverYachtTotalOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_رحلة_يخت_نهري", "إجمالي_رحلة_يخت_بطاقة"));
        return riverYachtTotal(s.get("ركاب"), s.get("سعر_راكب"),
                s.get("وجبات"), s.get("سعر_وجبة"));
    }

    private static Map<String, Object> squashValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("ساعات", (long) (int) num(s.get("ساعات")));
        out.put("ملاعب", (long) (int) num(s.get("ملاعب")));
        out.put("إجمالي", squashTotal(s.get("ساعات"),
                s.get("سعر_ساعة"), s.get("ملاعب")));
        out.put("نصيب_ملعب", squashShare(s.get("ساعات"),
                s.get("سعر_ساعة"), s.get("ملاعب")));
        out.put("مؤكد", truthy(s.get("مؤكد")));
        return out;
    }
    public static Object squashCourtCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_حجز_ملعب_اسكواش",
                "bolt",
                new String[]{"ساعات", "سعر_ساعة", "ملاعب", "مؤكد"},
                new Object[]{2L, 0L, 1L, false},
                SahlWaveBF::squashValueOf,
                (s, v) -> new String[]{
                    text(v.get("ملاعب")) + " ملاعبة لمدة "
                            + text(v.get("ساعات")) + " ساعة",
                    "الإجمالي " + text(v.get("إجمالي"))
                            + " ج.م — نصيب الملاعبة "
                            + text(v.get("نصيب_ملعب")) + " ج.م",
                    truthy(v.get("مؤكد")) ? "مؤكد" : "مش مؤكد"},
                null, "بدل تأكيد الاسكواش",
                toggleField("مؤكد"), true);
    }
    public static Object squashValue(Object view) {
        return squashValueOf(cardState(handle(view,
                "بطاقة_حجز_ملعب_اسكواش", "قيمة_ملعب_اسكواش")));
    }
    public static Object toggleSquashConfirm(Object view) {
        return cardAct(view, "بطاقة_حجز_ملعب_اسكواش",
                "بدل_تأكيد_اسكواش", SahlWaveBF::squashValueOf,
                toggleField("مؤكد"), true);
    }
    public static Object squashTotalOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_حجز_ملعب_اسكواش", "إجمالي_اسكواش_بطاقة"));
        return squashTotal(s.get("ساعات"), s.get("سعر_ساعة"),
                s.get("ملاعب"));
    }
}
