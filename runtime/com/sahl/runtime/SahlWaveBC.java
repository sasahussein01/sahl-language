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
 * موجة BC — أندرويد وتصميم: توزيع وقت يومي بحصة
 * وتراكمي ومقارنة هدف/إنجاز أسبوعي ومؤشر تركيز جلسات
 * وقراءة كتب صباحاً ومساءً (Canvas)، منتقيات ارتفاع
 * بطاقة ملخص وسمك شريط تقدم ومسافة أيقونة ونص وحجم
 * صورة رمزية قائمة، حقلا رمز معمل علوم شكلي وطول قامة
 * يدوي، وبطاقات ولوحات زجاجية (سباحة/تخييم/كاراتيه/
 * اجتماعات/قطار سياحي/باديل/تصوير/رياضة/صناديق تخزين/
 * حديقة/جدول ضرب/مجلات/خياطة/دراجات هوائية).
 * نفس دلالات wave_bc_android.py.
 * حدود: البيانات المعطاة حالة وردود، مش دروس ولا تأجير
 * ولا رحلة ولا حجز ولا صيانة حقيقية؛ مؤشر التركيز
 * وصفحات القراءة أرقام معطاة مش قياس انتباه ولا تتبع
 * قراءة؛ المنتقيات قيم dp معلنة، ورمز المعمل AB1234
 * تنسيق شكلي مش حجز، وطول القامة يدوي ومرجع 180 سم
 * معلن للمقارنة مش قياس طبي؛ الزجاج تدرج شفاف بلمعة
 * وحدود، والضبابية الحقيقية في زجاج_سائل على API 31+.
 * لم يتم اختبار هذه الموجة على هاتف Galaxy A72 الحقيقي.
 */
public final class SahlWaveBC {
    private SahlWaveBC() {}

    private static final int[] PALETTE = {
        0xFF1F4E5F, 0xFFB7794C, 0xFF6B7F59,
        0xFF8A7B5C, 0xFF2E6E6A, 0xFF7A8B6F,
        0xFF9C6644, 0xFF546E7A};
    private static final String[][] SUMMARY_HEIGHTS = {
        {"مدمجة", "96"}, {"متوازنة", "112"}, {"مريحة", "128"}, {"واسعة", "144"}};
    private static final String[][] PROGRESS_THICKNESSES = {
        {"رفيع", "4"}, {"متوازن", "6"}, {"سميك", "8"}, {"أسمك", "10"}};
    private static final String[][] ICON_TEXT_GAPS = {
        {"مدمجة", "6"}, {"متوازنة", "8"}, {"مريحة", "12"}, {"واسعة", "16"}};
    private static final String[][] LIST_AVATAR_SIZES = {
        {"صغيرة", "36"}, {"متوازنة", "40"}, {"كبيرة", "48"}, {"ضخمة", "56"}};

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
            if (kind.equals(m.get("__uiBC"))) return m;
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
            g.setStroke(dp(c, 1), 0xAA1F4E5F);
            box.setBackground(g);
            SahlUI.softShadow(box, SahlUI.ELEVATION_HIGH);
        } else {
            box.setBackground(bg(c, SahlUI.SURFACE, SahlUI.RADIUS));
            SahlUI.softShadow(box, SahlUI.ELEVATION);
        }
        parent.addView(box, SahlUI.lp(parent, 10));
        SahlUI.enter(box, parent.getChildCount());
        Map<String, Object> m = state(box);
        m.put("__uiBC", kind);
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
    public static Object dailyTimeTotal(Object items) {
        double total = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"ساعات", "hours", "0"}}))
            total += Math.max(0, num(r.get("ساعات")));
        return round1(total);
    }
    public static Object dailyShare(Object count, Object total) {
        if (num(total) <= 0) return 0L;
        return round1(Math.max(0, Math.min(num(total),
                num(count))) / num(total) * 100);
    }
    public static Object dailyTimeLabel(Object count, Object total) {
        double share = num(dailyShare(count, total));
        if (share >= 40) return "مهيمن";
        if (share >= 25) return "كبير";
        if (share >= 12) return "متوسط";
        return "صغير";
    }
    public static Object weeklyGoalDiff(Object goal, Object done) {
        return round2(num(done) - num(goal));
    }
    public static Object weeklyGoalPercent(Object goal,
                                            Object done) {
        if (num(goal) == 0)
            return num(done) > 0 ? 100L : 0L;
        return round1((num(done) - num(goal))
                / Math.abs(num(goal)) * 100);
    }
    public static Object weeklyGoalDirection(Object goal,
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
        List<Map<String, Object>> rows = namedRows(items,
                new String[][]{{"مؤشر", "index", "0"}});
        if (rows.isEmpty()) return 0L;
        double total = 0;
        for (Map<String, Object> r : rows)
            total += Math.max(0, Math.min(100, num(r.get("مؤشر"))));
        return round1(total / rows.size());
    }
    public static Object readingDayTotal(Object morning, Object evening) {
        return round1(Math.max(0, num(morning))
                + Math.max(0, num(evening)));
    }
    public static Object readingMorningShare(Object morning,
                                          Object evening) {
        double total = num(readingDayTotal(morning, evening));
        if (total <= 0) return 0L;
        return round1(Math.max(0, num(morning)) / total * 100);
    }
    public static Object readingDayState(Object morning, Object evening) {
        double total = num(readingDayTotal(morning, evening));
        if (total >= 30) return "مرتفع";
        if (total >= 15) return "متوسط مرتفع";
        if (total >= 5) return "متوازن";
        return "منخفض";
    }
    private static Object tableValue(String[][] table, Object name) {
        String wanted = text(name).trim();
        for (String[] row : table)
            if (row[0].equals(wanted))
                return Long.parseLong(row[1]);
        return -1L;
    }
    public static Object summaryHeightDp(Object name) {
        return tableValue(SUMMARY_HEIGHTS, name);
    }
    public static Object progressThicknessDp(Object name) {
        return tableValue(PROGRESS_THICKNESSES, name);
    }
    public static Object iconTextGapDp(Object name) {
        return tableValue(ICON_TEXT_GAPS, name);
    }
    public static Object listAvatarDp(Object name) {
        return tableValue(LIST_AVATAR_SIZES, name);
    }
    public static Object normalizeLabCode(Object value) {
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
    public static Object isValidLabCode(Object value) {
        return !text(normalizeLabCode(value)).isEmpty();
    }
    public static Object labCodeNumber(Object value) {
        String code = text(normalizeLabCode(value));
        return code.isEmpty() ? -1L
                : (long) Integer.parseInt(code.substring(2));
    }
    public static Object heightLabel(Object centimeters) {
        double v = num(centimeters);
        if (v < 50 || v > 250) return "غير محسوبة";
        if (v <= 160) return "نطاق قصير";
        if (v <= 180) return "نطاق متوسط";
        if (v <= 200) return "نطاق طويل";
        return "نطاق طويل جداً";
    }
    public static Object heightLeft(Object centimeters) {
        return round1(180 - num(centimeters));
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
    public static Object campingGearTotal(Object hours,
                                           Object pricePerHour,
                                           Object kits) {
        return round2(Math.max(0, num(hours))
                * Math.max(0, num(pricePerHour))
                * Math.max(0, (int) num(kits)));
    }
    public static Object campingGearShare(Object hours,
                                           Object pricePerHour,
                                           Object kits) {
        if (num(kits) <= 0) return 0L;
        return round2(num(campingGearTotal(hours, pricePerHour,
                kits)) / num(kits));
    }
    public static Object karateLeft(Object total,
                                         Object attended) {
        return sessionLeft(total, attended);
    }
    public static Object karatePrice(Object totalPrice,
                                          Object total) {
        return sessionPrice(totalPrice, total);
    }
    public static Object photographySessionsLeft(Object total, Object used) {
        return sessionLeft(total, used);
    }
    public static Object photographySessionPrice(Object totalPrice,
                                        Object total) {
        return sessionPrice(totalPrice, total);
    }
    public static Object meetingHallTotal(Object seats,
                                              Object pricePerSeat) {
        return round2(Math.max(0, (int) num(seats))
                * Math.max(0, num(pricePerSeat)));
    }
    public static Object meetingHallBalance(Object seats,
                                        Object pricePerSeat,
                                        Object deposit) {
        return round2(Math.max(0,
                num(meetingHallTotal(seats, pricePerSeat))
                        - Math.max(0, num(deposit))));
    }
    public static Object touristTrainTotal(Object passengers,
                                       Object passengerPrice,
                                       Object meals,
                                       Object mealPrice) {
        return round2(Math.max(0, (int) num(passengers))
                        * Math.max(0, num(passengerPrice))
                + Math.max(0, (int) num(meals))
                        * Math.max(0, num(mealPrice)));
    }
    public static Object trainPassengerShare(Object passengers,
                                            Object passengerPrice,
                                            Object meals,
                                            Object mealPrice) {
        if (num(passengers) <= 0) return 0L;
        return round2(num(touristTrainTotal(passengers, passengerPrice,
                meals, mealPrice)) / num(passengers));
    }
    public static Object padelTotal(Object hours,
                                     Object pricePerHour,
                                     Object courts) {
        return round2(Math.max(0, num(hours))
                * Math.max(0, num(pricePerHour))
                * Math.max(0, (int) num(courts)));
    }
    public static Object padelShare(Object hours,
                                     Object pricePerHour,
                                     Object courts) {
        if (num(courts) <= 0) return 0L;
        return round2(num(padelTotal(hours, pricePerHour,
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
    public static Object sportsItemsMissing(Object items) {
        return leftTotals(items, "عدد", "جاهز",
                "count", "ready")[0];
    }
    public static Object sportsBagPercent(Object items) {
        long[] t = leftTotals(items, "عدد", "جاهز",
                "count", "ready");
        return percent(t[1], t[2]);
    }
    public static Object storageBoxesLeft(Object items) {
        return leftTotals(items, "صناديق", "مرتبة",
                "boxes", "sorted")[0];
    }
    public static Object storageBoxPercent(Object items) {
        long[] t = leftTotals(items, "صناديق", "مرتبة",
                "boxes", "sorted");
        return percent(t[1], t[2]);
    }
    public static Object gardenItemsMissing(Object items) {
        return leftTotals(items, "عدد", "متوفر",
                "count", "available")[0];
    }
    public static Object gardenStockPercent(Object items) {
        long[] t = leftTotals(items, "عدد", "متوفر",
                "count", "available");
        return percent(t[1], t[2]);
    }
    public static Object multiplicationRowsLeft(Object items) {
        return leftTotals(items, "صفوف", "حفظت",
                "rows", "memorized")[0];
    }
    public static Object multiplicationPercent(Object items) {
        long[] t = leftTotals(items, "صفوف", "حفظت",
                "rows", "memorized");
        return percent(t[1], t[2]);
    }
    public static Object magazineLeftCount(Object items) {
        return leftTotals(items, "مجلات", "مرتبة",
                "magazines", "sorted")[0];
    }
    public static Object magazineSortingPercent(Object items) {
        long[] t = leftTotals(items, "مجلات", "مرتبة",
                "magazines", "sorted");
        return percent(t[1], t[2]);
    }
    public static Object sewingItemsMissing(Object items) {
        return leftTotals(items, "عدد", "جاهز",
                "count", "ready")[0];
    }
    public static Object sewingKitPercent(Object items) {
        long[] t = leftTotals(items, "عدد", "جاهز",
                "count", "ready");
        return percent(t[1], t[2]);
    }
    public static Object bicycleServicesOverdue(Object items) {
        long count = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"أيام_باقية", "days_left", "30"},
                        {"تم", "done", "false"}}))
            if ((int) num(r.get("أيام_باقية")) < 0
                    && !truthy(r.get("تم"))) count++;
        return count;
    }
    public static Object bicycleNextService(Object items) {
        long best = Long.MAX_VALUE;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"أيام_باقية", "days_left", "30"},
                        {"تم", "done", "false"}}))
            if (!truthy(r.get("تم")))
                best = Math.min(best,
                        (int) num(r.get("أيام_باقية")));
        return best == Long.MAX_VALUE ? -1L : best;
    }
    public static Object androidBcComponents() {
        List<Object> out = new ArrayList<>();
        String[] names = {
            "رسم_توزيع_وقت_يومي",
            "رسم_مقارنة_هدف_إنجاز_أسبوعي",
            "رسم_مؤشر_تركيز_جلسات",
            "رسم_قراءة_كتب_صباح_مساء",
            "منتقي_ارتفاع_بطاقة_ملخص",
            "منتقي_سمك_شريط_تقدم",
            "منتقي_مسافة_أيقونة_نص",
            "منتقي_حجم_صورة_رمزية_قائمة",
            "حقل_رمز_معمل_علوم",
            "حقل_طول_قامة_يدوي",
            "بطاقة_دروس_سباحة_أطفال",
            "لوحة_تجهيز_حقيبة_رياضة",
            "بطاقة_استئجار_معدات_تخييم",
            "لوحة_تنظيم_صناديق_تخزين",
            "بطاقة_حصص_كاراتيه_هادية",
            "لوحة_جرد_أدوات_حديقة",
            "بطاقة_دورة_تصوير_فوتوغرافي",
            "لوحة_متابعة_حفظ_جدول_ضرب",
            "بطاقة_تأجير_قاعة_اجتماعات",
            "لوحة_ترتيب_مجلات_شهرية",
            "بطاقة_رحلة_قطار_سياحي",
            "لوحة_تجهيز_عدة_خياطة",
            "بطاقة_حجز_ملعب_باديل",
            "لوحة_صيانة_دراجات_هوائية"};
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
    private static List<Map<String, Object>> validateDailyTime(
            Object value) {
        List<Map<String, Object>> rows = namedItems(value, 2, 12,
                "رسم_توزيع_وقت_يومي", new String[][]{
                {"ساعات", "hours", "0"}});
        double total = num(dailyTimeTotal(rows));
        if (total <= 0)
            throw new RuntimeException(
                    "توزيع الوقت اليومي لازم إجمالي موجب");
        if (total > 24)
            throw new RuntimeException(
                    "توزيع الوقت اليومي ماينفعش يعدي 24 ساعة");
        List<Map<String, Object>> out = new ArrayList<>();
        double cumulative = 0;
        for (Map<String, Object> r : rows) {
            double count = num(r.get("ساعات"));
            if (count < 0)
                throw new RuntimeException(
                        "ساعات النشاط ماينفعش سالباً");
            cumulative += count;
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("ساعات", norm(count));
            e.put("إجمالي", norm(total));
            e.put("نسبة", dailyShare(count, total));
            e.put("تراكمي", dailyShare(cumulative, total));
            e.put("وصف", dailyTimeLabel(count, total));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateWeeklyGoal(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 10,
                "رسم_مقارنة_هدف_إنجاز_أسبوعي", new String[][]{
                {"هدف", "goal", "0"},
                {"أنجز", "done", "0"}})) {
            double goal = num(r.get("هدف"));
            double done = num(r.get("أنجز"));
            if (goal < 0 || done < 0)
                throw new RuntimeException(
                        "قيم الهدف والإنجاز ماينفعش تكون سالبة");
            if (goal == 0 && done == 0)
                throw new RuntimeException(
                        "عنصر الهدف والإنجاز لازم قيمة موجبة على الأقل");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("هدف", norm(goal));
            e.put("أنجز", norm(done));
            e.put("فرق", weeklyGoalDiff(goal, done));
            e.put("نسبة_انحراف", weeklyGoalPercent(goal, done));
            e.put("اتجاه", weeklyGoalDirection(goal, done));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateFocus(
            Object value) {
        List<Map<String, Object>> rows = namedItems(value, 2, 12,
                "رسم_مؤشر_تركيز_جلسات", new String[][]{
                {"مؤشر", "index", "0"}});
        double first = num(rows.get(0).get("مؤشر"));
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : rows) {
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
    private static List<Map<String, Object>> validateReading(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 10,
                "رسم_قراءة_كتب_صباح_مساء", new String[][]{
                {"صباح", "morning", "0"},
                {"مساء", "evening", "0"}})) {
            double morning = num(r.get("صباح"));
            double evening = num(r.get("مساء"));
            if (morning < 0 || evening < 0)
                throw new RuntimeException(
                        "صفحات الصباح والمساء ماينفعش يكون سالباً");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("صباح", norm(morning));
            e.put("مساء", norm(evening));
            e.put("مجموع", readingDayTotal(morning, evening));
            e.put("حصة_صباح", readingMorningShare(morning, evening));
            e.put("حالة", readingDayState(morning, evening));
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
    private static List<Map<String, Object>> validateSportsBag(
            Object value) {
        return validateProgress(value, "لوحة_تجهيز_حقيبة_رياضة",
                "عدد", "جاهز", "count", "ready", "5",
                "عدد أغراض الرياضة لازم موجب والجاهز بين صفر والعدد");
    }
    private static List<Map<String, Object>> validateStorageBox(
            Object value) {
        return validateProgress(value, "لوحة_تنظيم_صناديق_تخزين",
                "صناديق", "مرتبة", "boxes", "sorted", "6",
                "صناديق التخزين لازم موجبة والمرتبة بين صفر وعددها");
    }
    private static List<Map<String, Object>> validateGarden(
            Object value) {
        return validateProgress(value, "لوحة_جرد_أدوات_حديقة",
                "عدد", "متوفر", "count", "available", "10",
                "عدد أدوات الحديقة لازم موجب والمتوفر بين صفر والعدد");
    }
    private static List<Map<String, Object>> validateMultiplication(
            Object value) {
        return validateProgress(value, "لوحة_متابعة_حفظ_جدول_ضرب",
                "صفوف", "حفظت", "rows", "memorized", "24",
                "صفوف جدول الضرب لازم موجبة والمحفوظة بين صفر وعددها");
    }
    private static List<Map<String, Object>> validateMagazine(
            Object value) {
        return validateProgress(value, "لوحة_ترتيب_مجلات_شهرية",
                "مجلات", "مرتبة", "magazines", "sorted", "20",
                "المجلات الشهرية لازم موجبة والمرتبة بين صفر وعددها");
    }
    private static List<Map<String, Object>> validateSewing(
            Object value) {
        return validateProgress(value, "لوحة_تجهيز_عدة_خياطة",
                "عدد", "جاهز", "count", "ready", "8",
                "عدد أغراض الخياطة لازم موجب والجاهز بين صفر والعدد");
    }
    private static List<Map<String, Object>> validateBicycleService(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 24,
                "لوحة_صيانة_دراجات_هوائية", new String[][]{
                {"أيام_باقية", "days_left", "90"},
                {"تم", "done", "false"}})) {
            int days = (int) num(r.get("أيام_باقية"));
            if (days < -365 || days > 730)
                throw new RuntimeException(
                        "أيام صيانة الدراجات لازم -365..730");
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
    public static Object dailyTimeChart(ViewGroup parent,
                                                Object... args) {
        return chart(parent, args, "رسم_توزيع_وقت_يومي",
                "schedule", "توزيع الوقت اليومي", 260,
                SahlWaveBC::validateDailyTime,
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
    public static Object dailyTimeValue(Object view) {
        return chartValue(view, "رسم_توزيع_وقت_يومي",
                "قيمة_توزيع_وقت");
    }
    public static Object updateDailyTime(Object view,
                                               Object data) {
        return chartUpdate(view, data, "رسم_توزيع_وقت_يومي",
                "حدث_توزيع_وقت", SahlWaveBC::validateDailyTime);
    }
    public static Object dailyTimeBiggest(Object view) {
        return chartMetric(view, "رسم_توزيع_وقت_يومي",
                "أكبر_نشاط_يومي", "نسبة", false);
    }

    public static Object weeklyGoalChart(ViewGroup parent,
                                            Object... args) {
        return chart(parent, args, "رسم_مقارنة_هدف_إنجاز_أسبوعي",
                "arrow_upward", "مقارنة هدف وإنجاز أسبوعي", 260,
                SahlWaveBC::validateWeeklyGoal,
                (canvas, c, w, h, rows) -> {
                    double max = 1;
                    for (Map<String, Object> r : rows)
                        max = Math.max(max, Math.max(
                                num(r.get("هدف")),
                                num(r.get("أنجز"))));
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
    public static Object weeklyGoalValue(Object view) {
        return chartValue(view, "رسم_مقارنة_هدف_إنجاز_أسبوعي",
                "قيمة_هدف_إنجاز");
    }
    public static Object updateWeeklyGoal(Object view, Object data) {
        return chartUpdate(view, data, "رسم_مقارنة_هدف_إنجاز_أسبوعي",
                "حدث_هدف_إنجاز", SahlWaveBC::validateWeeklyGoal);
    }
    public static Object weeklyGoalBest(Object view) {
        return chartMetric(view, "رسم_مقارنة_هدف_إنجاز_أسبوعي",
                "أكبر_فرق_هدف", "فرق", false);
    }

    public static Object focusIndexChart(ViewGroup parent,
                                                Object... args) {
        return chart(parent, args, "رسم_مؤشر_تركيز_جلسات",
                "bolt", "مؤشر تركيز الجلسات", 260,
                SahlWaveBC::validateFocus,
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
    public static Object focusIndexValue(Object view) {
        return chartValue(view, "رسم_مؤشر_تركيز_جلسات",
                "قيمة_مؤشر_تركيز");
    }
    public static Object updateFocusIndex(Object view, Object data) {
        return chartUpdate(view, data, "رسم_مؤشر_تركيز_جلسات",
                "حدث_مؤشر_تركيز", SahlWaveBC::validateFocus);
    }
    public static Object focusIndexTop(Object view) {
        return chartMetric(view, "رسم_مؤشر_تركيز_جلسات",
                "أعلى_مؤشر_تركيز", "مؤشر", false);
    }

    public static Object readingPagesChart(ViewGroup parent,
                                            Object... args) {
        return chart(parent, args, "رسم_قراءة_كتب_صباح_مساء",
                "favorite", "قراءة الكتب صباحاً ومساءً", 260,
                SahlWaveBC::validateReading,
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
    public static Object readingPagesValue(Object view) {
        return chartValue(view, "رسم_قراءة_كتب_صباح_مساء",
                "قيمة_قراءة_كتب");
    }
    public static Object updateReadingPages(Object view, Object data) {
        return chartUpdate(view, data, "رسم_قراءة_كتب_صباح_مساء",
                "حدث_قراءة_كتب", SahlWaveBC::validateReading);
    }
    public static Object readingPeakDay(Object view) {
        return chartMetric(view, "رسم_قراءة_كتب_صباح_مساء",
                "أعلى_قراءة_يوم", "مجموع", false);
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
    public static Object summaryHeightPicker(ViewGroup parent,
                                               Object... args) {
        return optionPicker(parent, args, "منتقي_ارتفاع_بطاقة_ملخص",
                "tune", SUMMARY_HEIGHTS);
    }
    public static Object summaryHeightValue(Object view) {
        return optionValue(view, "منتقي_ارتفاع_بطاقة_ملخص",
                "قيمة_ارتفاع_ملخص");
    }
    public static Object setSummaryHeight(Object view,
                                            Object value) {
        return setOption(view, "منتقي_ارتفاع_بطاقة_ملخص",
                "عين_ارتفاع_ملخص", SUMMARY_HEIGHTS, value);
    }
    public static Object summaryHeightOf(Object view) {
        return summaryHeightDp(summaryHeightValue(view));
    }
    public static Object progressThicknessPicker(ViewGroup parent,
                                            Object... args) {
        return optionPicker(parent, args, "منتقي_سمك_شريط_تقدم",
                "menu", PROGRESS_THICKNESSES);
    }
    public static Object progressThicknessValue(Object view) {
        return optionValue(view, "منتقي_سمك_شريط_تقدم",
                "قيمة_سمك_تقدم");
    }
    public static Object setProgressThickness(Object view, Object value) {
        return setOption(view, "منتقي_سمك_شريط_تقدم",
                "عين_سمك_تقدم", PROGRESS_THICKNESSES, value);
    }
    public static Object progressThicknessOf(Object view) {
        return progressThicknessDp(progressThicknessValue(view));
    }
    public static Object iconTextGapPicker(ViewGroup parent,
                                           Object... args) {
        return optionPicker(parent, args, "منتقي_مسافة_أيقونة_نص",
                "apps", ICON_TEXT_GAPS);
    }
    public static Object iconTextGapValue(Object view) {
        return optionValue(view, "منتقي_مسافة_أيقونة_نص",
                "قيمة_مسافة_أيقونة");
    }
    public static Object setIconTextGap(Object view, Object value) {
        return setOption(view, "منتقي_مسافة_أيقونة_نص",
                "عين_مسافة_أيقونة", ICON_TEXT_GAPS, value);
    }
    public static Object iconTextGapOf(Object view) {
        return iconTextGapDp(iconTextGapValue(view));
    }
    public static Object listAvatarPicker(ViewGroup parent,
                                             Object... args) {
        return optionPicker(parent, args, "منتقي_حجم_صورة_رمزية_قائمة",
                "menu", LIST_AVATAR_SIZES);
    }
    public static Object listAvatarValue(Object view) {
        return optionValue(view, "منتقي_حجم_صورة_رمزية_قائمة",
                "قيمة_صورة_رمزية");
    }
    public static Object setListAvatar(Object view, Object value) {
        return setOption(view, "منتقي_حجم_صورة_رمزية_قائمة",
                "عين_صورة_رمزية", LIST_AVATAR_SIZES, value);
    }
    public static Object listAvatarOf(Object view) {
        return listAvatarDp(listAvatarValue(view));
    }

    // ---------------- حقول ----------------
    public static Object labCodeInput(ViewGroup parent,
                                             Object... args) {
        String kind = "حقل_رمز_معمل_علوم";
        arity(args, 1, 3, kind);
        Object[] cb = new Object[1];
        Object[] rest = splitCb(args, cb);
        String title = text(rest[0]);
        String raw = rest.length > 1 && rest[1] != null
                ? text(rest[1]) : "";
        String value = raw.isEmpty() ? ""
                : text(normalizeLabCode(raw));
        if (!raw.isEmpty() && value.isEmpty())
            throw new RuntimeException(
                    "رمز المعمل لازم بصيغة AB1234");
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
                    : text(normalizeLabCode(typed));
            if (!typed.isEmpty() && normalized.isEmpty()) {
                status.setText("الصيغة لازم AB1234");
                return;
            }
            setValue(m, "value", normalized);
        });
        return box;
    }
    public static Object labCodeValue(Object view) {
        return handle(view, "حقل_رمز_معمل_علوم",
                "قيمة_رمز_معمل").get("value");
    }
    public static Object setLabCode(Object view, Object value) {
        Map<String, Object> m = handle(view, "حقل_رمز_معمل_علوم",
                "عين_رمز_معمل");
        String raw = text(value);
        String normalized = raw.isEmpty() ? ""
                : text(normalizeLabCode(raw));
        if (!raw.isEmpty() && normalized.isEmpty())
            throw new RuntimeException(
                    "رمز المعمل لازم بصيغة AB1234");
        setValue(m, "value", normalized);
        return normalized;
    }
    public static Object labCodeValid(Object view) {
        return isValidLabCode(labCodeValue(view));
    }
    private static Object parseHeight(Object value) {
        if (value == null || text(value).trim().isEmpty())
            return null;
        String s = arabicDigits(text(value).trim());
        if (!s.matches("\\d+(\\.\\d+)?"))
            throw new RuntimeException(
                    "طول القامة لازم رقماً بين 50 و250");
        double v = num(value);
        if (v < 50 || v > 250)
            throw new RuntimeException(
                    "طول القامة اليدوي لازم 50..250");
        return norm(v);
    }
    private static Map<String, Object> heightDict(Object v) {
        Map<String, Object> out = new LinkedHashMap<>();
        if (v == null) {
            out.put("قيمة", null);
            out.put("وصف", "غير محسوبة");
            out.put("باقي", null);
            out.put("مدخلة", false);
        } else {
            out.put("قيمة", v);
            out.put("وصف", heightLabel(v));
            out.put("باقي", heightLeft(v));
            out.put("مدخلة", true);
        }
        return out;
    }
    public static Object manualHeightInput(ViewGroup parent,
                                              Object... args) {
        String kind = "حقل_طول_قامة_يدوي";
        arity(args, 1, 3, kind);
        Object[] cb = new Object[1];
        Object[] rest = splitCb(args, cb);
        String title = text(rest[0]);
        Object value = rest.length > 1
                ? parseHeight(rest[1]) : null;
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
                + text(heightDict(value).get("وصف"))
                + " — طول يدوي، مش قياس طبي", 13f,
                SahlUI.TEXT_DIM, false);
        content.addView(status, SahlUI.lp(content, 2));
        m.put("__redraw", (Runnable) () -> {
            Object v = m.get("value");
            String s = v == null ? "" : text(v);
            if (!input.getText().toString().equals(s))
                input.setText(s);
            status.setText("الوصف: "
                    + text(heightDict(v).get("وصف"))
                    + " — طول يدوي، مش قياس طبي");
        });
        actionButton(content, "تأكيد الطول", true, () -> {
            try {
                Object parsed = parseHeight(
                        input.getText().toString());
                Object old = m.get("value");
                if (old == null ? parsed != null
                        : !old.equals(parsed)) {
                    m.put("value", parsed);
                    redraw(m);
                    fire(m, heightDict(parsed));
                }
            } catch (RuntimeException e) {
                status.setText(e.getMessage());
            }
        });
        return box;
    }
    public static Object heightValue(Object view) {
        return heightDict(handle(view, "حقل_طول_قامة_يدوي",
                "قيمة_طول_قامة").get("value"));
    }
    public static Object setHeight(Object view, Object value) {
        Map<String, Object> m = handle(view, "حقل_طول_قامة_يدوي",
                "عين_طول_قامة");
        Object parsed = parseHeight(value);
        Object old = m.get("value");
        if (old == null ? parsed != null : !old.equals(parsed)) {
            m.put("value", parsed);
            redraw(m);
            fire(m, heightDict(parsed));
        }
        return heightDict(parsed);
    }
    public static Object heightLabelOf(Object view) {
        return heightValue(view) instanceof Map
                ? ((Map<?, ?>) heightValue(view)).get("وصف")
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


    public static Object sportsBagBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_تجهيز_حقيبة_رياضة",
                "apps", "تجهيز حقيبة رياضة",
                SahlWaveBC::validateSportsBag,
                items -> "ناقص: " + text(sportsItemsMissing(items)) + " غرض — جاهز " + text(sportsBagPercent(items)) + "%",
                item -> text(item.get("جاهز")) + "/" + text(item.get("عدد")),
                "جهز غرض",
                item -> item.put("جاهز", (long) Math.min(
                        (int) num(item.get("عدد")),
                        (int) num(item.get("جاهز")) + 1)));
    }
    public static Object sportsBagValue(Object view) {
        return boardValue(view, "لوحة_تجهيز_حقيبة_رياضة", "قيمة_حقيبة_رياضة");
    }
    public static Object prepareSportsItem(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_تجهيز_حقيبة_رياضة", "جهز_غرض_رياضة",
                "جاهز", "عدد", SahlWaveBC::validateSportsBag);
    }
    public static Object sportsBagMissingOf(Object view) {
        return sportsItemsMissing(chartRows(handle(view,
                "لوحة_تجهيز_حقيبة_رياضة", "ناقص_حقيبة_رياضة_لوحة")));
    }

    public static Object storageBoxBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_تنظيم_صناديق_تخزين",
                "home", "تنظيم صناديق تخزين",
                SahlWaveBC::validateStorageBox,
                items -> "باقي: " + text(storageBoxesLeft(items)) + " صندوق — مرتب " + text(storageBoxPercent(items)) + "%",
                item -> text(item.get("مرتبة")) + "/" + text(item.get("صناديق")),
                "رتب صندوق",
                item -> item.put("مرتبة", (long) Math.min(
                        (int) num(item.get("صناديق")),
                        (int) num(item.get("مرتبة")) + 1)));
    }
    public static Object storageBoxValue(Object view) {
        return boardValue(view, "لوحة_تنظيم_صناديق_تخزين", "قيمة_صناديق_تخزين");
    }
    public static Object sortStorageBox(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_تنظيم_صناديق_تخزين", "رتب_صندوق_تخزين",
                "مرتبة", "صناديق", SahlWaveBC::validateStorageBox);
    }
    public static Object storageBoxLeftOf(Object view) {
        return storageBoxesLeft(chartRows(handle(view,
                "لوحة_تنظيم_صناديق_تخزين", "باقي_صناديق_لوحة")));
    }

    public static Object gardenToolsBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_جرد_أدوات_حديقة",
                "edit", "جرد أدوات حديقة",
                SahlWaveBC::validateGarden,
                items -> "ناقص: " + text(gardenItemsMissing(items)) + " أداة — متوفر " + text(gardenStockPercent(items)) + "%",
                item -> text(item.get("متوفر")) + "/" + text(item.get("عدد")),
                "وفر أداة",
                item -> item.put("متوفر", (long) Math.min(
                        (int) num(item.get("عدد")),
                        (int) num(item.get("متوفر")) + 1)));
    }
    public static Object gardenValue(Object view) {
        return boardValue(view, "لوحة_جرد_أدوات_حديقة", "قيمة_أدوات_حديقة");
    }
    public static Object stockGardenItem(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_جرد_أدوات_حديقة", "وفر_أداة_حديقة",
                "متوفر", "عدد", SahlWaveBC::validateGarden);
    }
    public static Object gardenMissingOf(Object view) {
        return gardenItemsMissing(chartRows(handle(view,
                "لوحة_جرد_أدوات_حديقة", "ناقص_أدوات_حديقة_لوحة")));
    }

    public static Object multiplicationBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_متابعة_حفظ_جدول_ضرب",
                "apps", "متابعة حفظ جدول ضرب",
                SahlWaveBC::validateMultiplication,
                items -> "باقي: " + text(multiplicationRowsLeft(items)) + " صف — حفظت " + text(multiplicationPercent(items)) + "%",
                item -> text(item.get("حفظت")) + "/" + text(item.get("صفوف")),
                "احفظ صف",
                item -> item.put("حفظت", (long) Math.min(
                        (int) num(item.get("صفوف")),
                        (int) num(item.get("حفظت")) + 1)));
    }
    public static Object multiplicationValue(Object view) {
        return boardValue(view, "لوحة_متابعة_حفظ_جدول_ضرب", "قيمة_حفظ_جدول_ضرب");
    }
    public static Object advanceMultiplicationRow(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_متابعة_حفظ_جدول_ضرب", "تقدم_صف_ضرب",
                "حفظت", "صفوف", SahlWaveBC::validateMultiplication);
    }
    public static Object multiplicationLeftOf(Object view) {
        return multiplicationRowsLeft(chartRows(handle(view,
                "لوحة_متابعة_حفظ_جدول_ضرب", "باقي_صفوف_ضرب_لوحة")));
    }

    public static Object magazineBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_ترتيب_مجلات_شهرية",
                "favorite", "ترتيب مكتبة منزلية",
                SahlWaveBC::validateMagazine,
                items -> "باقي: " + text(magazineLeftCount(items)) + " مجلة — مرتبة " + text(magazineSortingPercent(items)) + "%",
                item -> text(item.get("مرتبة")) + "/" + text(item.get("مجلات")),
                "رتب مجلة",
                item -> item.put("مرتبة", (long) Math.min(
                        (int) num(item.get("مجلات")),
                        (int) num(item.get("مرتبة")) + 1)));
    }
    public static Object magazineValue(Object view) {
        return boardValue(view, "لوحة_ترتيب_مجلات_شهرية", "قيمة_مجلات_شهرية");
    }
    public static Object sortMagazine(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_ترتيب_مجلات_شهرية", "رتب_مجلة_شهرية",
                "مرتبة", "مجلات", SahlWaveBC::validateMagazine);
    }
    public static Object magazineLeftOf(Object view) {
        return magazineLeftCount(chartRows(handle(view,
                "لوحة_ترتيب_مجلات_شهرية", "باقي_مجلات_لوحة")));
    }

    public static Object sewingKitBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_تجهيز_عدة_خياطة",
                "bolt", "تجهيز عدة خياطة",
                SahlWaveBC::validateSewing,
                items -> "ناقص: " + text(sewingItemsMissing(items)) + " غرض — جاهز " + text(sewingKitPercent(items)) + "%",
                item -> text(item.get("جاهز")) + "/" + text(item.get("عدد")),
                "جهز غرض",
                item -> item.put("جاهز", (long) Math.min(
                        (int) num(item.get("عدد")),
                        (int) num(item.get("جاهز")) + 1)));
    }
    public static Object sewingValue(Object view) {
        return boardValue(view, "لوحة_تجهيز_عدة_خياطة", "قيمة_عدة_خياطة");
    }
    public static Object prepareSewingItem(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_تجهيز_عدة_خياطة", "جهز_غرض_خياطة",
                "جاهز", "عدد", SahlWaveBC::validateSewing);
    }
    public static Object sewingMissingOf(Object view) {
        return sewingItemsMissing(chartRows(handle(view,
                "لوحة_تجهيز_عدة_خياطة", "ناقص_عدة_خياطة_لوحة")));
    }

    public static Object bicycleServiceBoard(ViewGroup parent,
                                            Object... args) {
        return board(parent, args, "لوحة_صيانة_دراجات_هوائية",
                "build", "صيانة دراجات هوائية",
                SahlWaveBC::validateBicycleService,
                items -> "متأخرة: "
                        + text(bicycleServicesOverdue(items))
                        + " — الأقرب بعد "
                        + text(bicycleNextService(items)) + " يوم",
                item -> truthy(item.get("تم")) ? "تم"
                        : "باقي " + text(item.get("أيام_باقية"))
                                + " يوم",
                "بدل حالة",
                item -> item.put("تم", !truthy(item.get("تم"))));
    }
    public static Object bicycleServiceValue(Object view) {
        return boardValue(view, "لوحة_صيانة_دراجات_هوائية",
                "قيمة_لوحة_دراجات");
    }
    public static Object toggleBicycleServiceDone(Object view,
                                             Object itemName) {
        return boardToggle(view, itemName,
                "لوحة_صيانة_دراجات_هوائية", "بدل_تم_صيانة_دراجة",
                SahlWaveBC::validateBicycleService);
    }
    public static Object bicycleOverdueOf(Object view) {
        return bicycleServicesOverdue(chartRows(handle(view,
                "لوحة_صيانة_دراجات_هوائية",
                "متأخرات_صيانة_دراجات_لوحة")));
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
            case "بطاقة_دروس_سباحة_أطفال":
                if (num(s.get("دروس")) <= 0)
                    throw new RuntimeException(
                            "دروس السباحة لازم تكون موجبة");
                if (num(s.get("حضر")) < 0
                        || num(s.get("حضر")) > num(s.get("دروس")))
                    throw new RuntimeException(
                            "دروس السباحة المحضورة لازم بين صفر والكل");
                if (num(s.get("سعر")) < 0)
                    throw new RuntimeException(
                            "سعر دروس السباحة ماينفعش سالباً");
                break;
            case "بطاقة_استئجار_معدات_تخييم":
                if (num(s.get("ساعات")) < 1
                        || num(s.get("ساعات")) > 24)
                    throw new RuntimeException(
                            "ساعات استئجار المعدات لازم 1..24");
                if (num(s.get("سعر_ساعة")) < 0
                        || num(s.get("أطقم")) <= 0)
                    throw new RuntimeException(
                            "سعر ساعة المعدات وعدد الأطقم لازم موجبين");
                break;
            case "بطاقة_حصص_كاراتيه_هادية":
                if (num(s.get("حصص")) <= 0)
                    throw new RuntimeException(
                            "حصص الكاراتيه لازم تكون موجبة");
                if (num(s.get("حضر")) < 0
                        || num(s.get("حضر"))
                                > num(s.get("حصص")))
                    throw new RuntimeException(
                            "حصص الكاراتيه المحضورة لازم بين صفر والكل");
                if (num(s.get("سعر")) < 0)
                    throw new RuntimeException(
                            "سعر حصص الكاراتيه ماينفعش سالباً");
                break;
            case "بطاقة_دورة_تصوير_فوتوغرافي":
                if (num(s.get("حصص")) <= 0)
                    throw new RuntimeException(
                            "جلسات التصوير لازم تكون موجبة");
                if (num(s.get("حضر")) < 0
                        || num(s.get("حضر"))
                                > num(s.get("حصص")))
                    throw new RuntimeException(
                            "جلسات التصوير المحضورة لازم بين صفر والكل");
                if (num(s.get("سعر")) < 0)
                    throw new RuntimeException(
                            "سعر دورة التصوير ماينفعش سالباً");
                break;
            case "بطاقة_تأجير_قاعة_اجتماعات":
                if (num(s.get("مقاعد")) < 1
                        || num(s.get("مقاعد")) > 40)
                    throw new RuntimeException(
                            "مقاعد قاعة الاجتماعات لازم 1..40");
                if (num(s.get("سعر_مقعد")) < 0)
                    throw new RuntimeException(
                            "سعر مقعد قاعة الاجتماعات ماينفعش سالباً");
                if (num(s.get("عربون")) < 0
                        || num(s.get("عربون")) > num(
                                meetingHallTotal(
                                        s.get("مقاعد"),
                                        s.get("سعر_مقعد"))))
                    throw new RuntimeException(
                            "عربون قاعة الاجتماعات لازم بين صفر والإجمالي");
                break;
            case "بطاقة_رحلة_قطار_سياحي":
                if (num(s.get("ركاب")) < 1
                        || num(s.get("ركاب")) > 60)
                    throw new RuntimeException(
                            "ركاب رحلة القطار لازم 1..60");
                if (num(s.get("سعر_راكب")) < 0
                        || num(s.get("وجبات")) < 0
                        || num(s.get("سعر_وجبة")) < 0)
                    throw new RuntimeException(
                            "أسعار رحلة القطار ووجباتها ماينفعش سالبة");
                break;
            case "بطاقة_حجز_ملعب_باديل":
                if (num(s.get("ساعات")) < 1
                        || num(s.get("ساعات")) > 12)
                    throw new RuntimeException(
                            "ساعات حجز الباديل لازم 1..12");
                if (num(s.get("سعر_ساعة")) < 0
                        || num(s.get("ملاعب")) <= 0)
                    throw new RuntimeException(
                            "سعر ساعة الباديل وعدد الملاعب لازم موجبين");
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
        out.put("سعر_درس", swimmingSessionPrice(s.get("سعر"),
                s.get("دروس")));
        out.put("نسبة", percent(num(s.get("حضر")),
                num(s.get("دروس"))));
        return out;
    }
    public static Object swimmingLessonsCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_دروس_سباحة_أطفال",
                "edit",
                new String[]{"دروس", "حضر", "سعر"},
                new Object[]{10L, 0L, 0L},
                SahlWaveBC::swimmingValueOf,
                (s, v) -> new String[]{
                    "حضر " + text(v.get("حضر")) + " من "
                            + text(v.get("دروس")) + " لقاء",
                    "باقي " + text(v.get("باقية"))
                            + " درس — سعر الدرس "
                            + text(v.get("سعر_درس")) + " ج.م"},
                "نسبة", "احضر درس سباحة",
                incrementField("حضر", "دروس"), false);
    }
    public static Object swimmingValue(Object view) {
        return swimmingValueOf(cardState(handle(view,
                "بطاقة_دروس_سباحة_أطفال", "قيمة_دروس_سباحة")));
    }
    public static Object attendSwimming(Object view) {
        return cardAct(view, "بطاقة_دروس_سباحة_أطفال",
                "احضر_درس_سباحة", SahlWaveBC::swimmingValueOf,
                incrementField("حضر", "دروس"), false);
    }
    public static Object swimmingLeftOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_دروس_سباحة_أطفال", "باقي_دروس_سباحة_بطاقة"));
        return swimmingSessionsLeft(s.get("دروس"), s.get("حضر"));
    }

    private static Map<String, Object> campingGearValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("ساعات", (long) (int) num(s.get("ساعات")));
        out.put("أطقم", (long) (int) num(s.get("أطقم")));
        out.put("إجمالي", campingGearTotal(s.get("ساعات"),
                s.get("سعر_ساعة"), s.get("أطقم")));
        out.put("نصيب_طقم", campingGearShare(s.get("ساعات"),
                s.get("سعر_ساعة"), s.get("أطقم")));
        out.put("جاهز", truthy(s.get("جاهز")));
        return out;
    }
    public static Object campingGearCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_استئجار_معدات_تخييم",
                "bolt",
                new String[]{"ساعات", "سعر_ساعة", "أطقم", "جاهز"},
                new Object[]{2L, 0L, 1L, false},
                SahlWaveBC::campingGearValueOf,
                (s, v) -> new String[]{
                    text(v.get("أطقم")) + " طقم لمدة "
                            + text(v.get("ساعات")) + " ساعة",
                    "الإجمالي " + text(v.get("إجمالي"))
                            + " ج.م — نصيب الطقم "
                            + text(v.get("نصيب_طقم")) + " ج.م",
                    truthy(v.get("جاهز")) ? "جاهز" : "مش جاهز"},
                null, "بدل جاهزية المعدات",
                toggleField("جاهز"), true);
    }
    public static Object campingGearValue(Object view) {
        return campingGearValueOf(cardState(handle(view,
                "بطاقة_استئجار_معدات_تخييم", "قيمة_معدات_تخييم")));
    }
    public static Object toggleCampingReady(Object view) {
        return cardAct(view, "بطاقة_استئجار_معدات_تخييم",
                "بدل_جاهزية_معدات", SahlWaveBC::campingGearValueOf,
                toggleField("جاهز"), true);
    }
    public static Object campingGearTotalOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_استئجار_معدات_تخييم", "إجمالي_معدات_بطاقة"));
        return campingGearTotal(s.get("ساعات"), s.get("سعر_ساعة"),
                s.get("أطقم"));
    }

    private static Map<String, Object> karateValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("حصص", (long) (int) num(s.get("حصص")));
        out.put("حضر", (long) (int) num(s.get("حضر")));
        out.put("باقية", karateLeft(s.get("حصص"),
                s.get("حضر")));
        out.put("سعر_الحصة", karatePrice(s.get("سعر"),
                s.get("حصص")));
        out.put("نسبة", percent(num(s.get("حضر")),
                num(s.get("حصص"))));
        return out;
    }
    public static Object karateClassesCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_حصص_كاراتيه_هادية",
                "apps",
                new String[]{"حصص", "حضر", "سعر"},
                new Object[]{24L, 0L, 0L},
                SahlWaveBC::karateValueOf,
                (s, v) -> new String[]{
                    "حضر " + text(v.get("حضر")) + " من "
                            + text(v.get("حصص")) + " حصة",
                    "باقي " + text(v.get("باقية"))
                            + " حصة — سعر الحصة "
                            + text(v.get("سعر_الحصة")) + " ج.م"},
                "نسبة", "احضر حصة كاراتيه",
                incrementField("حضر", "حصص"), false);
    }
    public static Object karateValue(Object view) {
        return karateValueOf(cardState(handle(view,
                "بطاقة_حصص_كاراتيه_هادية", "قيمة_حصص_كاراتيه")));
    }
    public static Object attendKarateClass(Object view) {
        return cardAct(view, "بطاقة_حصص_كاراتيه_هادية",
                "احضر_حصة_كاراتيه", SahlWaveBC::karateValueOf,
                incrementField("حضر", "حصص"), false);
    }
    public static Object karateLeftOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_حصص_كاراتيه_هادية",
                "باقي_حصص_كاراتيه_بطاقة"));
        return karateLeft(s.get("حصص"), s.get("حضر"));
    }

    private static Map<String, Object> photographyValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("حصص", (long) (int) num(s.get("حصص")));
        out.put("حضر", (long) (int) num(s.get("حضر")));
        out.put("باقية", photographySessionsLeft(s.get("حصص"),
                s.get("حضر")));
        out.put("سعر_جلسة_تصوير", photographySessionPrice(s.get("سعر"),
                s.get("حصص")));
        out.put("نسبة", percent(num(s.get("حضر")),
                num(s.get("حصص"))));
        return out;
    }
    public static Object photographyCourseCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_دورة_تصوير_فوتوغرافي",
                "apps",
                new String[]{"حصص", "حضر", "سعر"},
                new Object[]{20L, 0L, 0L},
                SahlWaveBC::photographyValueOf,
                (s, v) -> new String[]{
                    "لعب " + text(v.get("حضر")) + " من "
                            + text(v.get("حصص")) + " مباراة",
                    "باقي " + text(v.get("باقية"))
                            + " حصة — سعر الحصة "
                            + text(v.get("سعر_جلسة_تصوير")) + " ج.م"},
                "نسبة", "احضر جلسة تصوير",
                incrementField("حضر", "حصص"), false);
    }
    public static Object photographyValue(Object view) {
        return photographyValueOf(cardState(handle(view,
                "بطاقة_دورة_تصوير_فوتوغرافي", "قيمة_دورة_تصوير")));
    }
    public static Object attendPhotographySession(Object view) {
        return cardAct(view, "بطاقة_دورة_تصوير_فوتوغرافي",
                "احضر_جلسة_تصوير", SahlWaveBC::photographyValueOf,
                incrementField("حضر", "حصص"), false);
    }
    public static Object photographyLeftOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_دورة_تصوير_فوتوغرافي",
                "باقي_جلسات_تصوير_بطاقة"));
        return photographySessionsLeft(s.get("حصص"), s.get("حضر"));
    }

    private static Map<String, Object> meetingHallValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("مقاعد", (long) (int) num(s.get("مقاعد")));
        out.put("إجمالي", meetingHallTotal(s.get("مقاعد"),
                s.get("سعر_مقعد")));
        out.put("عربون", norm(num(s.get("عربون"))));
        out.put("باقي", meetingHallBalance(s.get("مقاعد"),
                s.get("سعر_مقعد"), s.get("عربون")));
        out.put("نسبة_عربون", percent(num(s.get("عربون")),
                num(meetingHallTotal(s.get("مقاعد"),
                        s.get("سعر_مقعد")))));
        out.put("مؤكد", truthy(s.get("مؤكد")));
        return out;
    }
    public static Object meetingHallCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_تأجير_قاعة_اجتماعات",
                "home",
                new String[]{"مقاعد", "سعر_مقعد", "عربون", "مؤكد"},
                new Object[]{4L, 0L, 0L, false},
                SahlWaveBC::meetingHallValueOf,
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
    public static Object meetingHallValue(Object view) {
        return meetingHallValueOf(cardState(handle(view,
                "بطاقة_تأجير_قاعة_اجتماعات", "قيمة_قاعة_اجتماعات")));
    }
    public static Object toggleMeetingHallConfirm(Object view) {
        return cardAct(view, "بطاقة_تأجير_قاعة_اجتماعات",
                "بدل_تأكيد_قاعة_اجتماعات", SahlWaveBC::meetingHallValueOf,
                toggleField("مؤكد"), true);
    }
    public static Object meetingHallBalanceOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_تأجير_قاعة_اجتماعات", "باقي_قاعة_اجتماعات_بطاقة"));
        return meetingHallBalance(s.get("مقاعد"),
                s.get("سعر_مقعد"), s.get("عربون"));
    }

    private static Map<String, Object> nileValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("ركاب", (long) (int) num(s.get("ركاب")));
        out.put("وجبات", (long) (int) num(s.get("وجبات")));
        out.put("إجمالي", touristTrainTotal(s.get("ركاب"),
                s.get("سعر_راكب"), s.get("وجبات"),
                s.get("سعر_وجبة")));
        out.put("نصيب_راكب", trainPassengerShare(s.get("ركاب"),
                s.get("سعر_راكب"), s.get("وجبات"),
                s.get("سعر_وجبة")));
        out.put("جاهز", truthy(s.get("جاهز")));
        return out;
    }
    public static Object touristTrainCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_رحلة_قطار_سياحي",
                "favorite",
                new String[]{"ركاب", "سعر_راكب", "وجبات",
                        "سعر_وجبة", "جاهز"},
                new Object[]{4L, 0L, 0L, 0L, false},
                SahlWaveBC::nileValueOf,
                (s, v) -> new String[]{
                    text(v.get("ركاب")) + " راكب و"
                            + text(v.get("وجبات")) + " وجبة",
                    "الإجمالي " + text(v.get("إجمالي"))
                            + " ج.م — نصيب الراكب "
                            + text(v.get("نصيب_راكب")) + " ج.م",
                    truthy(v.get("جاهز")) ? "جاهز" : "مش جاهز"},
                null, "بدل جاهزية رحلة القطار",
                toggleField("جاهز"), true);
    }
    public static Object touristTrainValue(Object view) {
        return nileValueOf(cardState(handle(view,
                "بطاقة_رحلة_قطار_سياحي", "قيمة_رحلة_قطار")));
    }
    public static Object toggleTrainReady(Object view) {
        return cardAct(view, "بطاقة_رحلة_قطار_سياحي",
                "بدل_جاهزية_قطار", SahlWaveBC::nileValueOf,
                toggleField("جاهز"), true);
    }
    public static Object touristTrainTotalOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_رحلة_قطار_سياحي", "إجمالي_رحلة_قطار_بطاقة"));
        return touristTrainTotal(s.get("ركاب"), s.get("سعر_راكب"),
                s.get("وجبات"), s.get("سعر_وجبة"));
    }

    private static Map<String, Object> padelValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("ساعات", (long) (int) num(s.get("ساعات")));
        out.put("ملاعب", (long) (int) num(s.get("ملاعب")));
        out.put("إجمالي", padelTotal(s.get("ساعات"),
                s.get("سعر_ساعة"), s.get("ملاعب")));
        out.put("نصيب_ملعب", padelShare(s.get("ساعات"),
                s.get("سعر_ساعة"), s.get("ملاعب")));
        out.put("مؤكد", truthy(s.get("مؤكد")));
        return out;
    }
    public static Object padelCourtCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_حجز_ملعب_باديل",
                "bolt",
                new String[]{"ساعات", "سعر_ساعة", "ملاعب", "مؤكد"},
                new Object[]{2L, 0L, 1L, false},
                SahlWaveBC::padelValueOf,
                (s, v) -> new String[]{
                    text(v.get("ملاعب")) + " ملاعبة لمدة "
                            + text(v.get("ساعات")) + " ساعة",
                    "الإجمالي " + text(v.get("إجمالي"))
                            + " ج.م — نصيب الملاعبة "
                            + text(v.get("نصيب_ملعب")) + " ج.م",
                    truthy(v.get("مؤكد")) ? "مؤكد" : "مش مؤكد"},
                null, "بدل تأكيد الباديل",
                toggleField("مؤكد"), true);
    }
    public static Object padelValue(Object view) {
        return padelValueOf(cardState(handle(view,
                "بطاقة_حجز_ملعب_باديل", "قيمة_ملعب_باديل")));
    }
    public static Object togglePadelConfirm(Object view) {
        return cardAct(view, "بطاقة_حجز_ملعب_باديل",
                "بدل_تأكيد_باديل", SahlWaveBC::padelValueOf,
                toggleField("مؤكد"), true);
    }
    public static Object padelTotalOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_حجز_ملعب_باديل", "إجمالي_باديل_بطاقة"));
        return padelTotal(s.get("ساعات"), s.get("سعر_ساعة"),
                s.get("ملاعب"));
    }
}
