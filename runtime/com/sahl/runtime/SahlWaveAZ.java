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
 * موجة AZ — أندرويد وتصميم: توزيع أحجام ملفات بحصة
 * وتراكمي ومقارنة مخطط/فعلي وجودة هواء داخلي واستهلاك
 * كهرباء أسبوعي (Canvas)، منتقيات حشوة بطاقة وسمك حدود
 * ومسافة فقرات وحجم أيقونة قائمة، حقلا رمز ورشة شكلي
 * ووزن طرد يدوي، وبطاقات ولوحات زجاجية (خط عربي/شنطة
 * سفر/قارب/رفوف مخزن/مسبح/نجارة/بيلاتس/قصيدة/قاعة ورشة/
 * كتب/رحلة مركب شراعي/تخييم/استوديو تسجيل/صيانة مكيفات).
 * نفس دلالات wave_az_android.py.
 * حدود: البيانات المعطاة حالة وردود، مش دروس ولا مسبح
 * ولا تأجير ولا رحلة ولا صيانة حقيقية؛ مؤشر الهواء
 * والكهرباء أرقام معطاة مش حساسات ولا عداد؛ المنتقيات
 * قيم معلنة، ورمز الورشة AB123 تنسيق شكلي مش حجز،
 * ووزن الطرد يدوي وحد 25 كجم معلن للمقارنة مش ميزان
 * ولا شركة شحن؛ الزجاج تدرج شفاف بلمعة وحدود،
 * والضبابية الحقيقية في زجاج_سائل على API 31+.
 * لم يتم اختبار هذه الموجة على هاتف Galaxy A72 الحقيقي.
 */
public final class SahlWaveAZ {
    private SahlWaveAZ() {}

    private static final int[] PALETTE = {
        0xFF2F4858, 0xFFC1666B, 0xFF7A8450,
        0xFF8A7B5C, 0xFF3E6B7E, 0xFF5E8C61,
        0xFFA15C48, 0xFF546E7A};
    private static final String[][] CARD_PADDINGS = {
        {"مدمجة", "12"}, {"متوازنة", "16"}, {"مريحة", "20"}, {"واسعة", "24"}};
    private static final String[][] BORDER_THICKNESSES = {
        {"رفيع", "1"}, {"متوازن", "2"}, {"سميك", "3"}, {"أسمك", "4"}};
    private static final String[][] PARAGRAPH_SPACINGS = {
        {"مدمجة", "6"}, {"متوازنة", "10"}, {"مريحة", "14"}, {"واسعة", "18"}};
    private static final String[][] MENU_ICON_SIZES = {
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
            if (kind.equals(m.get("__uiAZ"))) return m;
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
        m.put("__uiAZ", kind);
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
    public static Object fileSizeTotal(Object items) {
        double total = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"حجم", "size_mb", "0"}}))
            total += Math.max(0, num(r.get("حجم")));
        return round1(total);
    }
    public static Object fileShare(Object count, Object total) {
        if (num(total) <= 0) return 0L;
        return round1(Math.max(0, Math.min(num(total),
                num(count))) / num(total) * 100);
    }
    public static Object fileSizeLabel(Object count, Object total) {
        double share = num(fileShare(count, total));
        if (share >= 40) return "مهيمن";
        if (share >= 25) return "كبير";
        if (share >= 12) return "متوسط";
        return "صغير";
    }
    public static Object plannedActualDiff(Object planned, Object actual) {
        return round2(num(actual) - num(planned));
    }
    public static Object plannedActualPercent(Object planned,
                                            Object actual) {
        if (num(planned) == 0)
            return num(actual) > 0 ? 100L : 0L;
        return round1((num(actual) - num(planned))
                / Math.abs(num(planned)) * 100);
    }
    public static Object plannedActualDirection(Object planned,
                                              Object actual) {
        if (num(actual) > num(planned)) return "فوق المخطط";
        if (num(actual) < num(planned)) return "تحت المخطط";
        return "مطابق";
    }
    public static Object airGain(Object first, Object current) {
        return round1(num(current) - num(first));
    }
    public static Object airLevel(Object index) {
        double v = num(index);
        if (v >= 90) return "ممتاز";
        if (v >= 75) return "جيد";
        if (v >= 55) return "متوسط";
        return "ضعيف";
    }
    public static Object airAverage(Object items) {
        List<Map<String, Object>> rows = namedRows(items,
                new String[][]{{"مؤشر", "index", "0"}});
        if (rows.isEmpty()) return 0L;
        double total = 0;
        for (Map<String, Object> r : rows)
            total += Math.max(0, Math.min(100, num(r.get("مؤشر"))));
        return round1(total / rows.size());
    }
    public static Object powerDayTotal(Object daytime, Object night) {
        return round1(Math.max(0, num(daytime))
                + Math.max(0, num(night)));
    }
    public static Object powerDayShare(Object daytime,
                                          Object night) {
        double total = num(powerDayTotal(daytime, night));
        if (total <= 0) return 0L;
        return round1(Math.max(0, num(daytime)) / total * 100);
    }
    public static Object powerDayState(Object daytime, Object night) {
        double total = num(powerDayTotal(daytime, night));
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
    public static Object cardPaddingDp(Object name) {
        return tableValue(CARD_PADDINGS, name);
    }
    public static Object borderThicknessDp(Object name) {
        return tableValue(BORDER_THICKNESSES, name);
    }
    public static Object paragraphSpacingDp(Object name) {
        return tableValue(PARAGRAPH_SPACINGS, name);
    }
    public static Object navIconDp(Object name) {
        return tableValue(MENU_ICON_SIZES, name);
    }
    public static Object normalizeWorkshopCode(Object value) {
        String s = arabicDigits(text(value).trim()).toUpperCase()
                .replaceAll("[\\s_-]+", "");
        java.util.regex.Matcher m = java.util.regex.Pattern
                .compile("^([A-Z]{2})(\\d{3})$").matcher(s);
        String letter;
        int number;
        if (m.matches()) {
            letter = m.group(1);
            number = Integer.parseInt(m.group(2));
        } else {
            m = java.util.regex.Pattern
                    .compile("^(\\d{3})([A-Z]{2})$").matcher(s);
            if (!m.matches()) return "";
            number = Integer.parseInt(m.group(1));
            letter = m.group(2);
        }
        if (number < 100 || number > 999) return "";
        return letter + number;
    }
    public static Object isValidWorkshopCode(Object value) {
        return !text(normalizeWorkshopCode(value)).isEmpty();
    }
    public static Object workshopCodeNumber(Object value) {
        String code = text(normalizeWorkshopCode(value));
        return code.isEmpty() ? -1L
                : (long) Integer.parseInt(code.substring(2));
    }
    public static Object parcelLabel(Object kilograms) {
        double v = num(kilograms);
        if (v < 0 || v > 70) return "غير محسوبة";
        if (v <= 2) return "خفيف";
        if (v <= 10) return "متوسط";
        if (v <= 25) return "ثقيل";
        return "شحن خاص";
    }
    public static Object parcelLeft(Object kilograms) {
        return round1(25 - num(kilograms));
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
    public static Object smallBoatTotal(Object hours,
                                           Object pricePerHour,
                                           Object boats) {
        return round2(Math.max(0, num(hours))
                * Math.max(0, num(pricePerHour))
                * Math.max(0, (int) num(boats)));
    }
    public static Object smallBoatShare(Object hours,
                                           Object pricePerHour,
                                           Object boats) {
        if (num(boats) <= 0) return 0L;
        return round2(num(smallBoatTotal(hours, pricePerHour,
                boats)) / num(boats));
    }
    public static Object poolLeft(Object total,
                                         Object attended) {
        return sessionLeft(total, attended);
    }
    public static Object poolPrice(Object totalPrice,
                                          Object total) {
        return sessionPrice(totalPrice, total);
    }
    public static Object pilatesClassesLeft(Object total, Object used) {
        return sessionLeft(total, used);
    }
    public static Object pilatesClassPrice(Object totalPrice,
                                        Object total) {
        return sessionPrice(totalPrice, total);
    }
    public static Object workshopHallTotal(Object seats,
                                              Object pricePerSeat) {
        return round2(Math.max(0, (int) num(seats))
                * Math.max(0, num(pricePerSeat)));
    }
    public static Object workshopHallBalance(Object seats,
                                        Object pricePerSeat,
                                        Object deposit) {
        return round2(Math.max(0,
                num(workshopHallTotal(seats, pricePerSeat))
                        - Math.max(0, num(deposit))));
    }
    public static Object sailboatTripTotal(Object passengers,
                                       Object passengerPrice,
                                       Object meals,
                                       Object mealPrice) {
        return round2(Math.max(0, (int) num(passengers))
                        * Math.max(0, num(passengerPrice))
                + Math.max(0, (int) num(meals))
                        * Math.max(0, num(mealPrice)));
    }
    public static Object sailboatPassengerShare(Object passengers,
                                            Object passengerPrice,
                                            Object meals,
                                            Object mealPrice) {
        if (num(passengers) <= 0) return 0L;
        return round2(num(sailboatTripTotal(passengers, passengerPrice,
                meals, mealPrice)) / num(passengers));
    }
    public static Object studioTotal(Object hours,
                                     Object pricePerHour,
                                     Object courts) {
        return round2(Math.max(0, num(hours))
                * Math.max(0, num(pricePerHour))
                * Math.max(0, (int) num(courts)));
    }
    public static Object studioShare(Object hours,
                                     Object pricePerHour,
                                     Object courts) {
        if (num(courts) <= 0) return 0L;
        return round2(num(studioTotal(hours, pricePerHour,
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
    public static Object tripItemsMissing(Object items) {
        return leftTotals(items, "عدد", "جاهز",
                "count", "ready")[0];
    }
    public static Object tripBagPercent(Object items) {
        long[] t = leftTotals(items, "عدد", "جاهز",
                "count", "ready");
        return percent(t[1], t[2]);
    }
    public static Object storageShelvesLeft(Object items) {
        return leftTotals(items, "رفوف", "مرتبة",
                "shelves", "sorted")[0];
    }
    public static Object storageShelfPercent(Object items) {
        long[] t = leftTotals(items, "رفوف", "مرتبة",
                "shelves", "sorted");
        return percent(t[1], t[2]);
    }
    public static Object carpentryItemsMissing(Object items) {
        return leftTotals(items, "عدد", "متوفر",
                "count", "available")[0];
    }
    public static Object carpentryStockPercent(Object items) {
        long[] t = leftTotals(items, "عدد", "متوفر",
                "count", "available");
        return percent(t[1], t[2]);
    }
    public static Object poemVersesLeft(Object items) {
        return leftTotals(items, "أبيات", "حفظت",
                "verses", "memorized")[0];
    }
    public static Object poemPercent(Object items) {
        long[] t = leftTotals(items, "أبيات", "حفظت",
                "verses", "memorized");
        return percent(t[1], t[2]);
    }
    public static Object homeLibraryLeftCount(Object items) {
        return leftTotals(items, "كتب", "مرتبة",
                "books", "sorted")[0];
    }
    public static Object homeLibrarySortingPercent(Object items) {
        long[] t = leftTotals(items, "كتب", "مرتبة",
                "books", "sorted");
        return percent(t[1], t[2]);
    }
    public static Object picnicItemsMissing(Object items) {
        return leftTotals(items, "عدد", "جاهز",
                "count", "ready")[0];
    }
    public static Object picnicKitPercent(Object items) {
        long[] t = leftTotals(items, "عدد", "جاهز",
                "count", "ready");
        return percent(t[1], t[2]);
    }
    public static Object airconServicesOverdue(Object items) {
        long count = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"أيام_باقية", "days_left", "30"},
                        {"تم", "done", "false"}}))
            if ((int) num(r.get("أيام_باقية")) < 0
                    && !truthy(r.get("تم"))) count++;
        return count;
    }
    public static Object airconNextService(Object items) {
        long best = Long.MAX_VALUE;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"أيام_باقية", "days_left", "30"},
                        {"تم", "done", "false"}}))
            if (!truthy(r.get("تم")))
                best = Math.min(best,
                        (int) num(r.get("أيام_باقية")));
        return best == Long.MAX_VALUE ? -1L : best;
    }
    public static Object androidAzComponents() {
        List<Object> out = new ArrayList<>();
        String[] names = {
            "رسم_توزيع_أحجام_ملفات",
            "رسم_مقارنة_مخطط_فعلي",
            "رسم_جودة_هواء_داخلي",
            "رسم_استهلاك_كهرباء_أسبوعي",
            "منتقي_حشوة_بطاقة",
            "منتقي_سمك_حدود_بطاقة",
            "منتقي_مسافة_فقرات",
            "منتقي_حجم_أيقونة_شريط_تنقل",
            "حقل_رمز_ورشة",
            "حقل_وزن_طرد_يدوي",
            "بطاقة_دروس_خط_عربي",
            "لوحة_تجهيز_حقيبة_رحلة",
            "بطاقة_استئجار_قارب_صغير",
            "لوحة_تنظيم_رفوف_مخزن",
            "بطاقة_اشتراك_مسبح_حي",
            "لوحة_جرد_أدوات_نجارة",
            "بطاقة_حصص_بيلاتس_هادية",
            "لوحة_متابعة_حفظ_قصيدة",
            "بطاقة_تأجير_قاعة_ورشة",
            "لوحة_ترتيب_مكتبة_منزلية",
            "بطاقة_رحلة_مركب_شراعي",
            "لوحة_تجهيز_عدة_نزهة",
            "بطاقة_حجز_استوديو_تسجيل",
            "لوحة_صيانة_مكيفات"};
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
    private static List<Map<String, Object>> validateFileSize(
            Object value) {
        List<Map<String, Object>> rows = namedItems(value, 2, 12,
                "رسم_توزيع_أحجام_ملفات", new String[][]{
                {"حجم", "size_mb", "0"}});
        double total = num(fileSizeTotal(rows));
        if (total <= 0)
            throw new RuntimeException(
                    "توزيع أحجام الملفات لازم إجمالي موجب");
        List<Map<String, Object>> out = new ArrayList<>();
        double cumulative = 0;
        for (Map<String, Object> r : rows) {
            double count = num(r.get("حجم"));
            if (count < 0)
                throw new RuntimeException(
                        "حجم الملف ماينفعش سالباً");
            cumulative += count;
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("حجم", norm(count));
            e.put("إجمالي", norm(total));
            e.put("نسبة", fileShare(count, total));
            e.put("تراكمي", fileShare(cumulative, total));
            e.put("وصف", fileSizeLabel(count, total));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validatePlannedActual(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 10,
                "رسم_مقارنة_مخطط_فعلي", new String[][]{
                {"مخطط", "planned", "0"},
                {"فعلي", "actual", "0"}})) {
            double planned = num(r.get("مخطط"));
            double actual = num(r.get("فعلي"));
            if (planned < 0 || actual < 0)
                throw new RuntimeException(
                        "قيم المخطط والفعلي ماينفعش تكون سالبة");
            if (planned == 0 && actual == 0)
                throw new RuntimeException(
                        "عنصر المخطط والفعلي لازم قيمة موجبة على الأقل");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("مخطط", norm(planned));
            e.put("فعلي", norm(actual));
            e.put("فرق", plannedActualDiff(planned, actual));
            e.put("نسبة_انحراف", plannedActualPercent(planned, actual));
            e.put("اتجاه", plannedActualDirection(planned, actual));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateAir(
            Object value) {
        List<Map<String, Object>> rows = namedItems(value, 2, 12,
                "رسم_جودة_هواء_داخلي", new String[][]{
                {"مؤشر", "index", "0"}});
        double first = num(rows.get(0).get("مؤشر"));
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : rows) {
            double index = num(r.get("مؤشر"));
            if (index < 0 || index > 100)
                throw new RuntimeException(
                        "مؤشر جودة الهواء لازم 0..100");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("مؤشر", norm(index));
            e.put("تغير_عن_أول", airGain(first, index));
            e.put("مستوى", airLevel(index));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validatePower(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 10,
                "رسم_استهلاك_كهرباء_أسبوعي", new String[][]{
                {"نهار", "daytime", "0"},
                {"ليل", "night", "0"}})) {
            double daytime = num(r.get("نهار"));
            double night = num(r.get("ليل"));
            if (daytime < 0 || night < 0)
                throw new RuntimeException(
                        "استهلاك النهار والليل ماينفعش يكون سالباً");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("نهار", norm(daytime));
            e.put("ليل", norm(night));
            e.put("مجموع", powerDayTotal(daytime, night));
            e.put("حصة_نهار", powerDayShare(daytime, night));
            e.put("حالة", powerDayState(daytime, night));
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
    private static List<Map<String, Object>> validateTripBag(
            Object value) {
        return validateProgress(value, "لوحة_تجهيز_حقيبة_رحلة",
                "عدد", "جاهز", "count", "ready", "5",
                "عدد أغراض الرحلة لازم موجب والجاهز بين صفر والعدد");
    }
    private static List<Map<String, Object>> validateStorageShelf(
            Object value) {
        return validateProgress(value, "لوحة_تنظيم_رفوف_مخزن",
                "رفوف", "مرتبة", "shelves", "sorted", "6",
                "رفوف المخزن لازم موجبة والمرتبة بين صفر وعددها");
    }
    private static List<Map<String, Object>> validateCarpentry(
            Object value) {
        return validateProgress(value, "لوحة_جرد_أدوات_نجارة",
                "عدد", "متوفر", "count", "available", "10",
                "عدد أدوات النجارة لازم موجب والمتوفر بين صفر والعدد");
    }
    private static List<Map<String, Object>> validatePoem(
            Object value) {
        return validateProgress(value, "لوحة_متابعة_حفظ_قصيدة",
                "أبيات", "حفظت", "verses", "memorized", "24",
                "أبيات القصيدة لازم موجبة والمحفوظة بين صفر وعددها");
    }
    private static List<Map<String, Object>> validateHomeLibrary(
            Object value) {
        return validateProgress(value, "لوحة_ترتيب_مكتبة_منزلية",
                "كتب", "مرتبة", "books", "sorted", "20",
                "كتب المكتبة لازم موجبة والمرتبة بين صفر وعددها");
    }
    private static List<Map<String, Object>> validatePicnic(
            Object value) {
        return validateProgress(value, "لوحة_تجهيز_عدة_نزهة",
                "عدد", "جاهز", "count", "ready", "8",
                "عدد أغراض النزهة لازم موجب والجاهز بين صفر والعدد");
    }
    private static List<Map<String, Object>> validateAirconService(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 24,
                "لوحة_صيانة_مكيفات", new String[][]{
                {"أيام_باقية", "days_left", "90"},
                {"تم", "done", "false"}})) {
            int days = (int) num(r.get("أيام_باقية"));
            if (days < -365 || days > 730)
                throw new RuntimeException(
                        "أيام صيانة المكيفات لازم -365..730");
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
    public static Object fileSizeChart(ViewGroup parent,
                                                Object... args) {
        return chart(parent, args, "رسم_توزيع_أحجام_ملفات",
                "folder", "توزيع أحجام الملفات", 260,
                SahlWaveAZ::validateFileSize,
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
    public static Object fileSizeValue(Object view) {
        return chartValue(view, "رسم_توزيع_أحجام_ملفات",
                "قيمة_توزيع_أحجام");
    }
    public static Object updateFileSize(Object view,
                                               Object data) {
        return chartUpdate(view, data, "رسم_توزيع_أحجام_ملفات",
                "حدث_توزيع_أحجام", SahlWaveAZ::validateFileSize);
    }
    public static Object fileBiggest(Object view) {
        return chartMetric(view, "رسم_توزيع_أحجام_ملفات",
                "أكبر_حجم_ملف", "نسبة", false);
    }

    public static Object plannedActualChart(ViewGroup parent,
                                            Object... args) {
        return chart(parent, args, "رسم_مقارنة_مخطط_فعلي",
                "arrow_upward", "مقارنة مخطط وفعلي", 260,
                SahlWaveAZ::validatePlannedActual,
                (canvas, c, w, h, rows) -> {
                    double max = 1;
                    for (Map<String, Object> r : rows)
                        max = Math.max(max, Math.max(
                                num(r.get("مخطط")),
                                num(r.get("فعلي"))));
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
                        float plannedW = (float) (num(r.get("مخطط"))
                                / max) * (right - left);
                        float actualW = (float) (num(r.get("فعلي"))
                                / max) * (right - left);
                        Paint planned = paint(0xFFB8C4CC, 1);
                        planned.setStyle(Paint.Style.FILL);
                        canvas.drawRoundRect(new RectF(left, y,
                                left + plannedW, y + barH),
                                dp(c, 5), dp(c, 5), planned);
                        Paint actual = paint(
                                num(r.get("فرق")) >= 0
                                        ? PALETTE[2] : PALETTE[1], 1);
                        actual.setStyle(Paint.Style.FILL);
                        canvas.drawRoundRect(new RectF(left,
                                y + barH + dp(c, 3),
                                left + actualW,
                                y + barH * 2 + dp(c, 3)),
                                dp(c, 5), dp(c, 5), actual);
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
    public static Object plannedActualValue(Object view) {
        return chartValue(view, "رسم_مقارنة_مخطط_فعلي",
                "قيمة_مخطط_فعلي");
    }
    public static Object updatePlannedActual(Object view, Object data) {
        return chartUpdate(view, data, "رسم_مقارنة_مخطط_فعلي",
                "حدث_مخطط_فعلي", SahlWaveAZ::validatePlannedActual);
    }
    public static Object plannedActualBest(Object view) {
        return chartMetric(view, "رسم_مقارنة_مخطط_فعلي",
                "أكبر_فرق_مخطط", "فرق", false);
    }

    public static Object airQualityChart(ViewGroup parent,
                                                Object... args) {
        return chart(parent, args, "رسم_جودة_هواء_داخلي",
                "bolt", "جودة الهواء الداخلي", 260,
                SahlWaveAZ::validateAir,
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
    public static Object airQualityValue(Object view) {
        return chartValue(view, "رسم_جودة_هواء_داخلي",
                "قيمة_جودة_هواء");
    }
    public static Object updateAirQuality(Object view, Object data) {
        return chartUpdate(view, data, "رسم_جودة_هواء_داخلي",
                "حدث_جودة_هواء", SahlWaveAZ::validateAir);
    }
    public static Object airQualityTop(Object view) {
        return chartMetric(view, "رسم_جودة_هواء_داخلي",
                "أعلى_مؤشر_هواء", "مؤشر", false);
    }

    public static Object weeklyPowerChart(ViewGroup parent,
                                            Object... args) {
        return chart(parent, args, "رسم_استهلاك_كهرباء_أسبوعي",
                "favorite", "استهلاك الكهرباء الأسبوعي", 260,
                SahlWaveAZ::validatePower,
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
                        float daytimeW = (float) (num(
                                r.get("نهار")) / max)
                                * (right - left);
                        float nightW = (float) (num(
                                r.get("ليل")) / max)
                                * (right - left);
                        Paint daytime = paint(PALETTE[1], 1);
                        daytime.setStyle(Paint.Style.FILL);
                        canvas.drawRoundRect(new RectF(left, y,
                                left + daytimeW, y + barH),
                                dp(c, 6), dp(c, 6), daytime);
                        Paint night = paint(PALETTE[0], 1);
                        night.setStyle(Paint.Style.FILL);
                        canvas.drawRoundRect(new RectF(
                                left + daytimeW, y,
                                left + daytimeW + nightW,
                                y + barH), dp(c, 6), dp(c, 6),
                                night);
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
    public static Object weeklyPowerValue(Object view) {
        return chartValue(view, "رسم_استهلاك_كهرباء_أسبوعي",
                "قيمة_استهلاك_كهرباء");
    }
    public static Object updateWeeklyPower(Object view, Object data) {
        return chartUpdate(view, data, "رسم_استهلاك_كهرباء_أسبوعي",
                "حدث_استهلاك_كهرباء", SahlWaveAZ::validatePower);
    }
    public static Object weeklyPeakDay(Object view) {
        return chartMetric(view, "رسم_استهلاك_كهرباء_أسبوعي",
                "أعلى_استهلاك_يوم", "مجموع", false);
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
    public static Object cardPaddingPicker(ViewGroup parent,
                                               Object... args) {
        return optionPicker(parent, args, "منتقي_حشوة_بطاقة",
                "tune", CARD_PADDINGS);
    }
    public static Object cardPaddingValue(Object view) {
        return optionValue(view, "منتقي_حشوة_بطاقة",
                "قيمة_حشوة_بطاقة");
    }
    public static Object setCardPadding(Object view,
                                            Object value) {
        return setOption(view, "منتقي_حشوة_بطاقة",
                "عين_حشوة_بطاقة", CARD_PADDINGS, value);
    }
    public static Object cardPaddingOf(Object view) {
        return cardPaddingDp(cardPaddingValue(view));
    }
    public static Object borderThicknessPicker(ViewGroup parent,
                                            Object... args) {
        return optionPicker(parent, args, "منتقي_سمك_حدود_بطاقة",
                "menu", BORDER_THICKNESSES);
    }
    public static Object borderThicknessValue(Object view) {
        return optionValue(view, "منتقي_سمك_حدود_بطاقة",
                "قيمة_سمك_حدود");
    }
    public static Object setBorderThickness(Object view, Object value) {
        return setOption(view, "منتقي_سمك_حدود_بطاقة",
                "عين_سمك_حدود", BORDER_THICKNESSES, value);
    }
    public static Object borderThicknessOf(Object view) {
        return borderThicknessDp(borderThicknessValue(view));
    }
    public static Object paragraphSpacingPicker(ViewGroup parent,
                                           Object... args) {
        return optionPicker(parent, args, "منتقي_مسافة_فقرات",
                "apps", PARAGRAPH_SPACINGS);
    }
    public static Object paragraphSpacingValue(Object view) {
        return optionValue(view, "منتقي_مسافة_فقرات",
                "قيمة_مسافة_فقرات");
    }
    public static Object setParagraphSpacing(Object view, Object value) {
        return setOption(view, "منتقي_مسافة_فقرات",
                "عين_مسافة_فقرات", PARAGRAPH_SPACINGS, value);
    }
    public static Object paragraphSpacingOf(Object view) {
        return paragraphSpacingDp(paragraphSpacingValue(view));
    }
    public static Object navIconPicker(ViewGroup parent,
                                             Object... args) {
        return optionPicker(parent, args, "منتقي_حجم_أيقونة_شريط_تنقل",
                "menu", MENU_ICON_SIZES);
    }
    public static Object navIconValue(Object view) {
        return optionValue(view, "منتقي_حجم_أيقونة_شريط_تنقل",
                "قيمة_أيقونة_شريط");
    }
    public static Object setMenuIcon(Object view, Object value) {
        return setOption(view, "منتقي_حجم_أيقونة_شريط_تنقل",
                "عين_أيقونة_شريط", MENU_ICON_SIZES, value);
    }
    public static Object navIconOf(Object view) {
        return navIconDp(navIconValue(view));
    }

    // ---------------- حقول ----------------
    public static Object workshopCodeInput(ViewGroup parent,
                                             Object... args) {
        String kind = "حقل_رمز_ورشة";
        arity(args, 1, 3, kind);
        Object[] cb = new Object[1];
        Object[] rest = splitCb(args, cb);
        String title = text(rest[0]);
        String raw = rest.length > 1 && rest[1] != null
                ? text(rest[1]) : "";
        String value = raw.isEmpty() ? ""
                : text(normalizeWorkshopCode(raw));
        if (!raw.isEmpty() && value.isEmpty())
            throw new RuntimeException(
                    "رمز الورشة لازم بصيغة AB123");
        LinearLayout box = card(parent, false, kind, "star", title);
        Map<String, Object> m = state(box);
        m.put("value", value);
        m.put("__cb", cb[0]);
        Context c = parent.getContext();
        EditText input = styledInput(c, value, "AB123",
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
                    : text(normalizeWorkshopCode(typed));
            if (!typed.isEmpty() && normalized.isEmpty()) {
                status.setText("الصيغة لازم AB123");
                return;
            }
            setValue(m, "value", normalized);
        });
        return box;
    }
    public static Object workshopCodeValue(Object view) {
        return handle(view, "حقل_رمز_ورشة",
                "قيمة_رمز_ورشة").get("value");
    }
    public static Object setWorkshopCode(Object view, Object value) {
        Map<String, Object> m = handle(view, "حقل_رمز_ورشة",
                "عين_رمز_ورشة");
        String raw = text(value);
        String normalized = raw.isEmpty() ? ""
                : text(normalizeWorkshopCode(raw));
        if (!raw.isEmpty() && normalized.isEmpty())
            throw new RuntimeException(
                    "رمز الورشة لازم بصيغة AB123");
        setValue(m, "value", normalized);
        return normalized;
    }
    public static Object workshopCodeValid(Object view) {
        return isValidWorkshopCode(workshopCodeValue(view));
    }
    private static Object parseParcel(Object value) {
        if (value == null || text(value).trim().isEmpty())
            return null;
        String s = arabicDigits(text(value).trim());
        if (!s.matches("\\d+(\\.\\d+)?"))
            throw new RuntimeException(
                    "وزن الطرد لازم رقماً بين 0 و70");
        double v = num(value);
        if (v < 0 || v > 70)
            throw new RuntimeException(
                    "وزن الطرد اليدوي لازم 0..70");
        return norm(v);
    }
    private static Map<String, Object> parcelDict(Object v) {
        Map<String, Object> out = new LinkedHashMap<>();
        if (v == null) {
            out.put("قيمة", null);
            out.put("وصف", "غير محسوبة");
            out.put("باقي", null);
            out.put("مدخلة", false);
        } else {
            out.put("قيمة", v);
            out.put("وصف", parcelLabel(v));
            out.put("باقي", parcelLeft(v));
            out.put("مدخلة", true);
        }
        return out;
    }
    public static Object manualParcelInput(ViewGroup parent,
                                              Object... args) {
        String kind = "حقل_وزن_طرد_يدوي";
        arity(args, 1, 3, kind);
        Object[] cb = new Object[1];
        Object[] rest = splitCb(args, cb);
        String title = text(rest[0]);
        Object value = rest.length > 1
                ? parseParcel(rest[1]) : null;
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
                + text(parcelDict(value).get("وصف"))
                + " — وزن يدوي، مش ميزان", 13f,
                SahlUI.TEXT_DIM, false);
        content.addView(status, SahlUI.lp(content, 2));
        m.put("__redraw", (Runnable) () -> {
            Object v = m.get("value");
            String s = v == null ? "" : text(v);
            if (!input.getText().toString().equals(s))
                input.setText(s);
            status.setText("الوصف: "
                    + text(parcelDict(v).get("وصف"))
                    + " — وزن يدوي، مش ميزان");
        });
        actionButton(content, "تأكيد الوزن", true, () -> {
            try {
                Object parsed = parseParcel(
                        input.getText().toString());
                Object old = m.get("value");
                if (old == null ? parsed != null
                        : !old.equals(parsed)) {
                    m.put("value", parsed);
                    redraw(m);
                    fire(m, parcelDict(parsed));
                }
            } catch (RuntimeException e) {
                status.setText(e.getMessage());
            }
        });
        return box;
    }
    public static Object parcelWeightValue(Object view) {
        return parcelDict(handle(view, "حقل_وزن_طرد_يدوي",
                "قيمة_وزن_طرد").get("value"));
    }
    public static Object setParcelWeight(Object view, Object value) {
        Map<String, Object> m = handle(view, "حقل_وزن_طرد_يدوي",
                "عين_وزن_طرد");
        Object parsed = parseParcel(value);
        Object old = m.get("value");
        if (old == null ? parsed != null : !old.equals(parsed)) {
            m.put("value", parsed);
            redraw(m);
            fire(m, parcelDict(parsed));
        }
        return parcelDict(parsed);
    }
    public static Object parcelLabelOf(Object view) {
        return parcelWeightValue(view) instanceof Map
                ? ((Map<?, ?>) parcelWeightValue(view)).get("وصف")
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


    public static Object tripBagBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_تجهيز_حقيبة_رحلة",
                "apps", "تجهيز حقيبة رحلة",
                SahlWaveAZ::validateTripBag,
                items -> "ناقص: " + text(tripItemsMissing(items)) + " غرض — جاهز " + text(tripBagPercent(items)) + "%",
                item -> text(item.get("جاهز")) + "/" + text(item.get("عدد")),
                "جهز غرض",
                item -> item.put("جاهز", (long) Math.min(
                        (int) num(item.get("عدد")),
                        (int) num(item.get("جاهز")) + 1)));
    }
    public static Object tripBagValue(Object view) {
        return boardValue(view, "لوحة_تجهيز_حقيبة_رحلة", "قيمة_حقيبة_رحلة");
    }
    public static Object prepareTripItem(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_تجهيز_حقيبة_رحلة", "جهز_غرض_رحلة",
                "جاهز", "عدد", SahlWaveAZ::validateTripBag);
    }
    public static Object tripBagMissingOf(Object view) {
        return tripItemsMissing(chartRows(handle(view,
                "لوحة_تجهيز_حقيبة_رحلة", "ناقص_حقيبة_رحلة_لوحة")));
    }

    public static Object storageShelfBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_تنظيم_رفوف_مخزن",
                "home", "تنظيم رفوف مخزن",
                SahlWaveAZ::validateStorageShelf,
                items -> "باقي: " + text(storageShelvesLeft(items)) + " رف — مرتب " + text(storageShelfPercent(items)) + "%",
                item -> text(item.get("مرتبة")) + "/" + text(item.get("رفوف")),
                "رتب رف",
                item -> item.put("مرتبة", (long) Math.min(
                        (int) num(item.get("رفوف")),
                        (int) num(item.get("مرتبة")) + 1)));
    }
    public static Object storageShelfValue(Object view) {
        return boardValue(view, "لوحة_تنظيم_رفوف_مخزن", "قيمة_رفوف_مخزن");
    }
    public static Object sortStorageShelf(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_تنظيم_رفوف_مخزن", "رتب_رف_مخزن",
                "مرتبة", "رفوف", SahlWaveAZ::validateStorageShelf);
    }
    public static Object storageShelfLeftOf(Object view) {
        return storageShelvesLeft(chartRows(handle(view,
                "لوحة_تنظيم_رفوف_مخزن", "باقي_رفوف_لوحة")));
    }

    public static Object carpentryToolsBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_جرد_أدوات_نجارة",
                "edit", "جرد أدوات نجارة",
                SahlWaveAZ::validateCarpentry,
                items -> "ناقص: " + text(carpentryItemsMissing(items)) + " أداة — متوفر " + text(carpentryStockPercent(items)) + "%",
                item -> text(item.get("متوفر")) + "/" + text(item.get("عدد")),
                "وفر أداة",
                item -> item.put("متوفر", (long) Math.min(
                        (int) num(item.get("عدد")),
                        (int) num(item.get("متوفر")) + 1)));
    }
    public static Object carpentryValue(Object view) {
        return boardValue(view, "لوحة_جرد_أدوات_نجارة", "قيمة_أدوات_نجارة");
    }
    public static Object stockCarpentryItem(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_جرد_أدوات_نجارة", "وفر_أداة_نجارة",
                "متوفر", "عدد", SahlWaveAZ::validateCarpentry);
    }
    public static Object carpentryMissingOf(Object view) {
        return carpentryItemsMissing(chartRows(handle(view,
                "لوحة_جرد_أدوات_نجارة", "ناقص_أدوات_نجارة_لوحة")));
    }

    public static Object poemMemorizeBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_متابعة_حفظ_قصيدة",
                "apps", "متابعة حفظ قصيدة",
                SahlWaveAZ::validatePoem,
                items -> "باقي: " + text(poemVersesLeft(items)) + " بيت — حفظت " + text(poemPercent(items)) + "%",
                item -> text(item.get("حفظت")) + "/" + text(item.get("أبيات")),
                "احفظ بيت",
                item -> item.put("حفظت", (long) Math.min(
                        (int) num(item.get("أبيات")),
                        (int) num(item.get("حفظت")) + 1)));
    }
    public static Object poemBoardValue(Object view) {
        return boardValue(view, "لوحة_متابعة_حفظ_قصيدة", "قيمة_حفظ_قصيدة");
    }
    public static Object advancePoemVerse(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_متابعة_حفظ_قصيدة", "تقدم_بيت_قصيدة",
                "حفظت", "أبيات", SahlWaveAZ::validatePoem);
    }
    public static Object poemBoardLeftOf(Object view) {
        return poemVersesLeft(chartRows(handle(view,
                "لوحة_متابعة_حفظ_قصيدة", "باقي_أبيات_قصيدة_لوحة")));
    }

    public static Object homeLibraryBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_ترتيب_مكتبة_منزلية",
                "favorite", "ترتيب مكتبة منزلية",
                SahlWaveAZ::validateHomeLibrary,
                items -> "باقي: " + text(homeLibraryLeftCount(items)) + " كتاب — مرتب " + text(homeLibrarySortingPercent(items)) + "%",
                item -> text(item.get("مرتبة")) + "/" + text(item.get("كتب")),
                "رتب كتاب",
                item -> item.put("مرتبة", (long) Math.min(
                        (int) num(item.get("كتب")),
                        (int) num(item.get("مرتبة")) + 1)));
    }
    public static Object homeLibraryValue(Object view) {
        return boardValue(view, "لوحة_ترتيب_مكتبة_منزلية", "قيمة_مكتبة_منزلية");
    }
    public static Object sortLibraryBook(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_ترتيب_مكتبة_منزلية", "رتب_كتاب_مكتبة",
                "مرتبة", "كتب", SahlWaveAZ::validateHomeLibrary);
    }
    public static Object homeLibraryLeftOf(Object view) {
        return homeLibraryLeftCount(chartRows(handle(view,
                "لوحة_ترتيب_مكتبة_منزلية", "باقي_مكتبة_لوحة")));
    }

    public static Object picnicKitBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_تجهيز_عدة_نزهة",
                "bolt", "تجهيز عدة نزهة",
                SahlWaveAZ::validatePicnic,
                items -> "ناقص: " + text(picnicItemsMissing(items)) + " غرض — جاهز " + text(picnicKitPercent(items)) + "%",
                item -> text(item.get("جاهز")) + "/" + text(item.get("عدد")),
                "جهز غرض",
                item -> item.put("جاهز", (long) Math.min(
                        (int) num(item.get("عدد")),
                        (int) num(item.get("جاهز")) + 1)));
    }
    public static Object picnicValue(Object view) {
        return boardValue(view, "لوحة_تجهيز_عدة_نزهة", "قيمة_عدة_نزهة");
    }
    public static Object preparePicnicItem(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_تجهيز_عدة_نزهة", "جهز_غرض_نزهة",
                "جاهز", "عدد", SahlWaveAZ::validatePicnic);
    }
    public static Object picnicMissingOf(Object view) {
        return picnicItemsMissing(chartRows(handle(view,
                "لوحة_تجهيز_عدة_نزهة", "ناقص_عدة_نزهة_لوحة")));
    }

    public static Object airconServiceBoard(ViewGroup parent,
                                            Object... args) {
        return board(parent, args, "لوحة_صيانة_مكيفات",
                "build", "صيانة مكيفات",
                SahlWaveAZ::validateAirconService,
                items -> "متأخرة: "
                        + text(airconServicesOverdue(items))
                        + " — الأقرب بعد "
                        + text(airconNextService(items)) + " يوم",
                item -> truthy(item.get("تم")) ? "تم"
                        : "باقي " + text(item.get("أيام_باقية"))
                                + " يوم",
                "بدل حالة",
                item -> item.put("تم", !truthy(item.get("تم"))));
    }
    public static Object airconServiceValue(Object view) {
        return boardValue(view, "لوحة_صيانة_مكيفات",
                "قيمة_لوحة_مكيفات");
    }
    public static Object toggleAirconServiceDone(Object view,
                                             Object itemName) {
        return boardToggle(view, itemName,
                "لوحة_صيانة_مكيفات", "بدل_تم_صيانة_مكيف",
                SahlWaveAZ::validateAirconService);
    }
    public static Object airconOverdueOf(Object view) {
        return airconServicesOverdue(chartRows(handle(view,
                "لوحة_صيانة_مكيفات",
                "متأخرات_صيانة_مكيفات_لوحة")));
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
            case "بطاقة_دروس_خط_عربي":
                if (num(s.get("دروس")) <= 0)
                    throw new RuntimeException(
                            "دروس الخط لازم تكون موجبة");
                if (num(s.get("حضر")) < 0
                        || num(s.get("حضر")) > num(s.get("دروس")))
                    throw new RuntimeException(
                            "دروس الخط المحضورة لازم بين صفر والكل");
                if (num(s.get("سعر")) < 0)
                    throw new RuntimeException(
                            "سعر دروس الخط ماينفعش سالباً");
                break;
            case "بطاقة_استئجار_قارب_صغير":
                if (num(s.get("ساعات")) < 1
                        || num(s.get("ساعات")) > 24)
                    throw new RuntimeException(
                            "ساعات استئجار القارب لازم 1..24");
                if (num(s.get("سعر_ساعة")) < 0
                        || num(s.get("قوارب")) <= 0)
                    throw new RuntimeException(
                            "سعر ساعة القارب وعدد القوارب لازم موجبين");
                break;
            case "بطاقة_اشتراك_مسبح_حي":
                if (num(s.get("زيارات")) <= 0)
                    throw new RuntimeException(
                            "زيارات مسبح الحي لازم تكون موجبة");
                if (num(s.get("استخدم")) < 0
                        || num(s.get("استخدم"))
                                > num(s.get("زيارات")))
                    throw new RuntimeException(
                            "زيارات مسبح الحي المستخدمة لازم بين صفر والكل");
                if (num(s.get("سعر")) < 0)
                    throw new RuntimeException(
                            "سعر اشتراك مسبح الحي ماينفعش سالباً");
                break;
            case "بطاقة_حصص_بيلاتس_هادية":
                if (num(s.get("حصص")) <= 0)
                    throw new RuntimeException(
                            "حصص البيلاتس لازم تكون موجبة");
                if (num(s.get("حضر")) < 0
                        || num(s.get("حضر"))
                                > num(s.get("حصص")))
                    throw new RuntimeException(
                            "حصص البيلاتس المحضورة لازم بين صفر والكل");
                if (num(s.get("سعر")) < 0)
                    throw new RuntimeException(
                            "سعر حصص البيلاتس ماينفعش سالباً");
                break;
            case "بطاقة_تأجير_قاعة_ورشة":
                if (num(s.get("مقاعد")) < 1
                        || num(s.get("مقاعد")) > 20)
                    throw new RuntimeException(
                            "مقاعد قاعة الورشة لازم 1..20");
                if (num(s.get("سعر_مقعد")) < 0)
                    throw new RuntimeException(
                            "سعر مقعد قاعة الورشة ماينفعش سالباً");
                if (num(s.get("عربون")) < 0
                        || num(s.get("عربون")) > num(
                                workshopHallTotal(
                                        s.get("مقاعد"),
                                        s.get("سعر_مقعد"))))
                    throw new RuntimeException(
                            "عربون قاعة الورشة لازم بين صفر والإجمالي");
                break;
            case "بطاقة_رحلة_مركب_شراعي":
                if (num(s.get("ركاب")) < 1
                        || num(s.get("ركاب")) > 60)
                    throw new RuntimeException(
                            "ركاب رحلة المركب لازم 1..60");
                if (num(s.get("سعر_راكب")) < 0
                        || num(s.get("وجبات")) < 0
                        || num(s.get("سعر_وجبة")) < 0)
                    throw new RuntimeException(
                            "أسعار رحلة المركب ووجباتها ماينفعش سالبة");
                break;
            case "بطاقة_حجز_استوديو_تسجيل":
                if (num(s.get("ساعات")) < 1
                        || num(s.get("ساعات")) > 12)
                    throw new RuntimeException(
                            "ساعات حجز الاستوديو لازم 1..12");
                if (num(s.get("سعر_ساعة")) < 0
                        || num(s.get("غرف")) <= 0)
                    throw new RuntimeException(
                            "سعر ساعة الاستوديو وعدد الغرف لازم موجبين");
                break;
            default:
                break;
        }
    }

    private static Map<String, Object> calligraphyValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("دروس", (long) (int) num(s.get("دروس")));
        out.put("حضر", (long) (int) num(s.get("حضر")));
        out.put("باقية", calligraphySessionsLeft(s.get("دروس"),
                s.get("حضر")));
        out.put("سعر_درس", calligraphySessionPrice(s.get("سعر"),
                s.get("دروس")));
        out.put("نسبة", percent(num(s.get("حضر")),
                num(s.get("دروس"))));
        return out;
    }
    public static Object calligraphyCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_دروس_خط_عربي",
                "edit",
                new String[]{"دروس", "حضر", "سعر"},
                new Object[]{10L, 0L, 0L},
                SahlWaveAZ::calligraphyValueOf,
                (s, v) -> new String[]{
                    "حضر " + text(v.get("حضر")) + " من "
                            + text(v.get("دروس")) + " لقاء",
                    "باقي " + text(v.get("باقية"))
                            + " درس — سعر الدرس "
                            + text(v.get("سعر_درس")) + " ج.م"},
                "نسبة", "احضر درس خط",
                incrementField("حضر", "دروس"), false);
    }
    public static Object calligraphyValue(Object view) {
        return calligraphyValueOf(cardState(handle(view,
                "بطاقة_دروس_خط_عربي", "قيمة_دروس_خط")));
    }
    public static Object attendCalligraphy(Object view) {
        return cardAct(view, "بطاقة_دروس_خط_عربي",
                "احضر_درس_خط", SahlWaveAZ::calligraphyValueOf,
                incrementField("حضر", "دروس"), false);
    }
    public static Object calligraphyLeftOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_دروس_خط_عربي", "باقي_دروس_خط_بطاقة"));
        return calligraphySessionsLeft(s.get("دروس"), s.get("حضر"));
    }

    private static Map<String, Object> smallBoatValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("ساعات", (long) (int) num(s.get("ساعات")));
        out.put("قوارب", (long) (int) num(s.get("قوارب")));
        out.put("إجمالي", smallBoatTotal(s.get("ساعات"),
                s.get("سعر_ساعة"), s.get("قوارب")));
        out.put("نصيب_قارب", smallBoatShare(s.get("ساعات"),
                s.get("سعر_ساعة"), s.get("قوارب")));
        out.put("جاهز", truthy(s.get("جاهز")));
        return out;
    }
    public static Object smallBoatCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_استئجار_قارب_صغير",
                "bolt",
                new String[]{"ساعات", "سعر_ساعة", "قوارب", "جاهز"},
                new Object[]{2L, 0L, 1L, false},
                SahlWaveAZ::smallBoatValueOf,
                (s, v) -> new String[]{
                    text(v.get("قوارب")) + " قارب لمدة "
                            + text(v.get("ساعات")) + " ساعة",
                    "الإجمالي " + text(v.get("إجمالي"))
                            + " ج.م — نصيب القارب "
                            + text(v.get("نصيب_قارب")) + " ج.م",
                    truthy(v.get("جاهز")) ? "جاهز" : "مش جاهز"},
                null, "بدل جاهزية القارب",
                toggleField("جاهز"), true);
    }
    public static Object smallBoatValue(Object view) {
        return smallBoatValueOf(cardState(handle(view,
                "بطاقة_استئجار_قارب_صغير", "قيمة_استئجار_قارب")));
    }
    public static Object toggleSmallBoatReady(Object view) {
        return cardAct(view, "بطاقة_استئجار_قارب_صغير",
                "بدل_جاهزية_قارب", SahlWaveAZ::smallBoatValueOf,
                toggleField("جاهز"), true);
    }
    public static Object smallBoatTotalOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_استئجار_قارب_صغير", "إجمالي_قارب_بطاقة"));
        return smallBoatTotal(s.get("ساعات"), s.get("سعر_ساعة"),
                s.get("قوارب"));
    }

    private static Map<String, Object> neighborhoodPoolValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("زيارات", (long) (int) num(s.get("زيارات")));
        out.put("استخدم", (long) (int) num(s.get("استخدم")));
        out.put("باقية", poolLeft(s.get("زيارات"),
                s.get("استخدم")));
        out.put("سعر_الزيارة", poolPrice(s.get("سعر"),
                s.get("زيارات")));
        out.put("نسبة", percent(num(s.get("استخدم")),
                num(s.get("زيارات"))));
        return out;
    }
    public static Object neighborhoodPoolCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_اشتراك_مسبح_حي",
                "apps",
                new String[]{"زيارات", "استخدم", "سعر"},
                new Object[]{24L, 0L, 0L},
                SahlWaveAZ::neighborhoodPoolValueOf,
                (s, v) -> new String[]{
                    "استخدم " + text(v.get("استخدم")) + " من "
                            + text(v.get("زيارات")) + " زيارة",
                    "باقي " + text(v.get("باقية"))
                            + " زيارة — سعر الزيارة "
                            + text(v.get("سعر_الزيارة")) + " ج.م"},
                "نسبة", "استخدم زيارة مسبح",
                incrementField("استخدم", "زيارات"), false);
    }
    public static Object neighborhoodPoolValue(Object view) {
        return neighborhoodPoolValueOf(cardState(handle(view,
                "بطاقة_اشتراك_مسبح_حي", "قيمة_مسبح_حي")));
    }
    public static Object usePoolVisit(Object view) {
        return cardAct(view, "بطاقة_اشتراك_مسبح_حي",
                "استخدم_زيارة_حمام_سباحة", SahlWaveAZ::neighborhoodPoolValueOf,
                incrementField("استخدم", "زيارات"), false);
    }
    public static Object neighborhoodPoolLeftOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_اشتراك_مسبح_حي",
                "باقي_زيارات_حمام_بطاقة"));
        return poolLeft(s.get("زيارات"), s.get("استخدم"));
    }

    private static Map<String, Object> pilatesValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("حصص", (long) (int) num(s.get("حصص")));
        out.put("حضر", (long) (int) num(s.get("حضر")));
        out.put("باقية", pilatesClassesLeft(s.get("حصص"),
                s.get("حضر")));
        out.put("سعر_حصة_بيلاتس", pilatesClassPrice(s.get("سعر"),
                s.get("حصص")));
        out.put("نسبة", percent(num(s.get("حضر")),
                num(s.get("حصص"))));
        return out;
    }
    public static Object pilatesClassesCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_حصص_بيلاتس_هادية",
                "apps",
                new String[]{"حصص", "حضر", "سعر"},
                new Object[]{20L, 0L, 0L},
                SahlWaveAZ::pilatesValueOf,
                (s, v) -> new String[]{
                    "لعب " + text(v.get("حضر")) + " من "
                            + text(v.get("حصص")) + " مباراة",
                    "باقي " + text(v.get("باقية"))
                            + " حصة — سعر الحصة "
                            + text(v.get("سعر_حصة_بيلاتس")) + " ج.م"},
                "نسبة", "احضر حصة بيلاتس",
                incrementField("حضر", "حصص"), false);
    }
    public static Object pilatesValue(Object view) {
        return pilatesValueOf(cardState(handle(view,
                "بطاقة_حصص_بيلاتس_هادية", "قيمة_حصص_بيلاتس")));
    }
    public static Object attendPilatesClass(Object view) {
        return cardAct(view, "بطاقة_حصص_بيلاتس_هادية",
                "احضر_حصة_بيلاتس", SahlWaveAZ::pilatesValueOf,
                incrementField("حضر", "حصص"), false);
    }
    public static Object pilatesLeftOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_حصص_بيلاتس_هادية",
                "باقي_حصص_بيلاتس_بطاقة"));
        return pilatesClassesLeft(s.get("حصص"), s.get("حضر"));
    }

    private static Map<String, Object> workshopHallValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("مقاعد", (long) (int) num(s.get("مقاعد")));
        out.put("إجمالي", workshopHallTotal(s.get("مقاعد"),
                s.get("سعر_مقعد")));
        out.put("عربون", norm(num(s.get("عربون"))));
        out.put("باقي", workshopHallBalance(s.get("مقاعد"),
                s.get("سعر_مقعد"), s.get("عربون")));
        out.put("نسبة_عربون", percent(num(s.get("عربون")),
                num(workshopHallTotal(s.get("مقاعد"),
                        s.get("سعر_مقعد")))));
        out.put("مؤكد", truthy(s.get("مؤكد")));
        return out;
    }
    public static Object workshopHallCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_تأجير_قاعة_ورشة",
                "home",
                new String[]{"مقاعد", "سعر_مقعد", "عربون", "مؤكد"},
                new Object[]{4L, 0L, 0L, false},
                SahlWaveAZ::workshopHallValueOf,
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
    public static Object workshopHallValue(Object view) {
        return workshopHallValueOf(cardState(handle(view,
                "بطاقة_تأجير_قاعة_ورشة", "قيمة_قاعة_ورشة")));
    }
    public static Object toggleWorkshopHallConfirm(Object view) {
        return cardAct(view, "بطاقة_تأجير_قاعة_ورشة",
                "بدل_تأكيد_قاعة_ورشة", SahlWaveAZ::workshopHallValueOf,
                toggleField("مؤكد"), true);
    }
    public static Object workshopHallBalanceOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_تأجير_قاعة_ورشة", "باقي_قاعة_بطاقة"));
        return workshopHallBalance(s.get("مقاعد"),
                s.get("سعر_مقعد"), s.get("عربون"));
    }

    private static Map<String, Object> nileValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("ركاب", (long) (int) num(s.get("ركاب")));
        out.put("وجبات", (long) (int) num(s.get("وجبات")));
        out.put("إجمالي", sailboatTripTotal(s.get("ركاب"),
                s.get("سعر_راكب"), s.get("وجبات"),
                s.get("سعر_وجبة")));
        out.put("نصيب_راكب", sailboatPassengerShare(s.get("ركاب"),
                s.get("سعر_راكب"), s.get("وجبات"),
                s.get("سعر_وجبة")));
        out.put("جاهز", truthy(s.get("جاهز")));
        return out;
    }
    public static Object sailboatTripCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_رحلة_مركب_شراعي",
                "favorite",
                new String[]{"ركاب", "سعر_راكب", "وجبات",
                        "سعر_وجبة", "جاهز"},
                new Object[]{4L, 0L, 0L, 0L, false},
                SahlWaveAZ::nileValueOf,
                (s, v) -> new String[]{
                    text(v.get("ركاب")) + " راكب و"
                            + text(v.get("وجبات")) + " وجبة",
                    "الإجمالي " + text(v.get("إجمالي"))
                            + " ج.م — نصيب الراكب "
                            + text(v.get("نصيب_راكب")) + " ج.م",
                    truthy(v.get("جاهز")) ? "جاهز" : "مش جاهز"},
                null, "بدل جاهزية رحلة المركب",
                toggleField("جاهز"), true);
    }
    public static Object sailboatTripValue(Object view) {
        return nileValueOf(cardState(handle(view,
                "بطاقة_رحلة_مركب_شراعي", "قيمة_رحلة_مركب")));
    }
    public static Object toggleSailboatReady(Object view) {
        return cardAct(view, "بطاقة_رحلة_مركب_شراعي",
                "بدل_جاهزية_مركب", SahlWaveAZ::nileValueOf,
                toggleField("جاهز"), true);
    }
    public static Object sailboatTotalOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_رحلة_مركب_شراعي", "إجمالي_رحلة_مركب_بطاقة"));
        return sailboatTripTotal(s.get("ركاب"), s.get("سعر_راكب"),
                s.get("وجبات"), s.get("سعر_وجبة"));
    }

    private static Map<String, Object> studioValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("ساعات", (long) (int) num(s.get("ساعات")));
        out.put("غرف", (long) (int) num(s.get("غرف")));
        out.put("إجمالي", studioTotal(s.get("ساعات"),
                s.get("سعر_ساعة"), s.get("غرف")));
        out.put("نصيب_غرفة", studioShare(s.get("ساعات"),
                s.get("سعر_ساعة"), s.get("غرف")));
        out.put("مؤكد", truthy(s.get("مؤكد")));
        return out;
    }
    public static Object recordingStudioCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_حجز_استوديو_تسجيل",
                "bolt",
                new String[]{"ساعات", "سعر_ساعة", "غرف", "مؤكد"},
                new Object[]{2L, 0L, 1L, false},
                SahlWaveAZ::studioValueOf,
                (s, v) -> new String[]{
                    text(v.get("غرف")) + " غرفة لمدة "
                            + text(v.get("ساعات")) + " ساعة",
                    "الإجمالي " + text(v.get("إجمالي"))
                            + " ج.م — نصيب الغرفة "
                            + text(v.get("نصيب_غرفة")) + " ج.م",
                    truthy(v.get("مؤكد")) ? "مؤكد" : "مش مؤكد"},
                null, "بدل تأكيد الاستوديو",
                toggleField("مؤكد"), true);
    }
    public static Object studioValue(Object view) {
        return studioValueOf(cardState(handle(view,
                "بطاقة_حجز_استوديو_تسجيل", "قيمة_استوديو_تسجيل")));
    }
    public static Object toggleStudioConfirm(Object view) {
        return cardAct(view, "بطاقة_حجز_استوديو_تسجيل",
                "بدل_تأكيد_استوديو", SahlWaveAZ::studioValueOf,
                toggleField("مؤكد"), true);
    }
    public static Object studioTotalOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_حجز_استوديو_تسجيل", "إجمالي_استوديو_بطاقة"));
        return studioTotal(s.get("ساعات"), s.get("سعر_ساعة"),
                s.get("غرف"));
    }
}
