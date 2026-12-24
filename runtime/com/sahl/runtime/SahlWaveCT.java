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
 * موجة CT — أندرويد وتصميم: ميزانية إضاءة مسرح عرائس ظل بحصة
 * وتراكمي وهدف أبيات شعر نبطي محفوظة ومؤشر نضج ثمار مانجو مزرعة
 * وساعات ربابة وسمسمية ربابة وسمسمية (Canvas)، منتقيات عرض درج
 * خرائط أطلس جانبي واستدارة بطاقة دعوة معرض أزياء تراثية وحشوة صف جدول تدريب رماية قوس
 * وحجم أيقونة شريط رسم خرائط ذهنية، حقلا رمز مشغل صيانة أبراج حمام زاجل شكلي وطول
 * لوح تزلج مائي يدوي، وبطاقات ولوحات زجاجية (مزمار بلدي/عدة
 * تصوير فلكي/قاعة بروفات فرقة نحاسية/أدراج خيوط تطريز حريري/حفر أرابيسك/ألوان
 * مائية/عطور طبيعية/حفظ أسماء كوكبات/تلفريك جبلي/عملات معدنية تذكارية/
 * كرة طائرة/عدة تخييم صحراوي ليلي/تعليق صوتي/مضخات منزلية).
 * نفس دلالات wave_ct_android.py.
 * حدود: البيانات المعطاة حالة وردود، مش حصص ولا تأجير
 * ولا حجز ولا فحص حقيقي؛ مؤشر النضج وساعات التوازن
 * والكتابة أرقام معطاة مش قياس نضج فعلي ولا تتبع
 * قراءة؛ المنتقيات قيم dp معلنة، ورمز مشغل صيانة أبراج الحمام الزاجل
 * ABC123 تنسيق شكلي مش عضوية، وطول لوح التزلج المائي يدوي
 * ومرجع 140 سم معلن للمقارنة؛ الزجاج تدرج شفاف بلمعة
 * وحدود، والضبابية الحقيقية في زجاج_سائل API 31+.
 * لم يتم اختبار هذه الموجة على هاتف Galaxy A72 الحقيقي.
 */
public final class SahlWaveCT {
    private SahlWaveCT() {}

    private static final int[] PALETTE = {
        0xFF33566B, 0xFFB07A4F, 0xFF5E7A61,
        0xFF7A6A53, 0xFF3E6B7A, 0xFF6E8B67,
        0xFF9A6A4A, 0xFF546E7A};
    private static final String[][] ATLAS_MAPS_INDEX_DRAWER_WIDTHS = {
        {"مدمجة", "280"}, {"متوازنة", "320"}, {"مريحة", "360"}, {"واسعة", "400"}};
    private static final String[][] HERITAGE_FASHION_INVITATION_RADII = {
        {"هادئة", "12"}, {"متوازنة", "18"}, {"مستديرة", "24"}, {"دائرية", "30"}};
    private static final String[][] ARCHERY_TRAINING_SCHEDULE_ROW_PADDINGS = {
        {"مدمجة", "12"}, {"متوازنة", "16"}, {"مريحة", "20"}, {"واسعة", "24"}};
    private static final String[][] MIND_MAP_TOOLBAR_ICON_SIZES = {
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
            if (kind.equals(m.get("__uiCT"))) return m;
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
        m.put("__uiCT", kind);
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
    public static Object shadowPuppetLightingBudgetTotal(Object items) {
        double total = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"مبلغ", "amount", "0"}}))
            total += Math.max(0, num(r.get("مبلغ")));
        return round1(total);
    }
    public static Object shadowPuppetLightingBudgetShare(Object count, Object total) {
        if (num(total) <= 0) return 0L;
        return round1(Math.max(0, Math.min(num(total),
                num(count))) / num(total) * 100);
    }
    public static Object shadowPuppetLightingBudgetLabel(Object count, Object total) {
        double share = num(shadowPuppetLightingBudgetShare(count, total));
        if (share >= 40) return "مهيمن";
        if (share >= 25) return "كبير";
        if (share >= 12) return "متوسط";
        return "صغير";
    }
    public static Object nabati_poetryLinesDiff(Object goal, Object done) {
        return round2(num(done) - num(goal));
    }
    public static Object nabati_poetryLinesPercent(Object goal,
                                            Object done) {
        if (num(goal) == 0)
            return num(done) > 0 ? 100L : 0L;
        return round1((num(done) - num(goal))
                / Math.abs(num(goal)) * 100);
    }
    public static Object nabati_poetryLinesDirection(Object goal,
                                              Object done) {
        if (num(done) > num(goal)) return "فوق الهدف";
        if (num(done) < num(goal)) return "تحت الهدف";
        return "مطابق";
    }
    public static Object mangoFarmRipenessGain(Object first, Object current) {
        return round1(num(current) - num(first));
    }
    public static Object mangoFarmRipenessLevel(Object index) {
        double v = num(index);
        if (v >= 90) return "ممتاز";
        if (v >= 75) return "جيد";
        if (v >= 55) return "متوسط";
        return "ضعيف";
    }
    public static Object mangoFarmRipenessAverage(Object items) {
        List<Map<String, Object>> words = namedRows(items,
                new String[][]{{"مؤشر", "index", "0"}});
        if (words.isEmpty()) return 0L;
        double total = 0;
        for (Map<String, Object> r : words)
            total += Math.max(0, Math.min(100, num(r.get("مؤشر"))));
        return round1(total / words.size());
    }
    public static Object rababaSimsimiyyaPracticeDayTotal(Object playing, Object notation) {
        return round1(Math.max(0, num(playing))
                + Math.max(0, num(notation)));
    }
    public static Object rababaPracticeShare(Object playing,
                                          Object notation) {
        double total = num(rababaSimsimiyyaPracticeDayTotal(playing, notation));
        if (total <= 0) return 0L;
        return round1(Math.max(0, num(playing)) / total * 100);
    }
    public static Object rababaSimsimiyyaPracticeDayState(Object playing, Object notation) {
        double total = num(rababaSimsimiyyaPracticeDayTotal(playing, notation));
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
    public static Object atlasMapsIndexDrawerWidthDp(Object name) {
        return tableValue(ATLAS_MAPS_INDEX_DRAWER_WIDTHS, name);
    }
    public static Object heritageFashionInvitationRadiusDp(Object name) {
        return tableValue(HERITAGE_FASHION_INVITATION_RADII, name);
    }
    public static Object archeryTrainingScheduleRowPaddingDp(Object name) {
        return tableValue(ARCHERY_TRAINING_SCHEDULE_ROW_PADDINGS, name);
    }
    public static Object mindMapToolbarIconSizeDp(Object name) {
        return tableValue(MIND_MAP_TOOLBAR_ICON_SIZES, name);
    }
    public static Object normalizeCarrierPigeonTowerServiceCode(Object value) {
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
    public static Object isValidCarrierPigeonTowerServiceCode(Object value) {
        return !text(normalizeCarrierPigeonTowerServiceCode(value)).isEmpty();
    }
    public static Object carrierPigeonTowerServiceCodeNumber(Object value) {
        String code = text(normalizeCarrierPigeonTowerServiceCode(value));
        return code.isEmpty() ? -1L
                : (long) Integer.parseInt(code.substring(3));
    }
    public static Object wakeboardLengthLabel(Object centimeters) {
        double v = num(centimeters);
        if (v < 80 || v > 200) return "غير محسوبة";
        if (v <= 100) return "ضيق";
        if (v <= 140) return "متوازن";
        if (v <= 170) return "واسع";
        return "واسع جداً";
    }
    public static Object wakeboardLengthLeft(Object centimeters) {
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
    public static Object baladiMizmarLessonsSessionsLeft(Object total,
                                          Object attended) {
        return sessionLeft(total, attended);
    }
    public static Object baladiMizmarLessonsSessionPrice(Object totalPrice,
                                          Object total) {
        return sessionPrice(totalPrice, total);
    }
    public static Object brassBandRehearsalHallTotal(Object amount,
                                           Object pricePerHour,
                                           Object kits) {
        return round2(Math.max(0, num(amount))
                * Math.max(0, num(pricePerHour))
                * Math.max(0, (int) num(kits)));
    }
    public static Object brassBandRehearsalHallShare(Object amount,
                                           Object pricePerHour,
                                           Object kits) {
        if (num(kits) <= 0) return 0L;
        return round2(num(brassBandRehearsalHallTotal(amount, pricePerHour,
                kits)) / num(kits));
    }
    public static Object arabesqueWoodCarvingLeft(Object total,
                                         Object attended) {
        return sessionLeft(total, attended);
    }
    public static Object arabesqueWoodCarvingPrice(Object totalPrice,
                                          Object total) {
        return sessionPrice(totalPrice, total);
    }
    public static Object naturalPerfumeWorkshopsLeft(Object total, Object used) {
        return sessionLeft(total, used);
    }
    public static Object naturalPerfumeWorkshopPrice(Object totalPrice,
                                        Object total) {
        return sessionPrice(totalPrice, total);
    }
    public static Object mountainCableCarTripTotal(Object seats,
                                              Object pricePerSeat) {
        return round2(Math.max(0, (int) num(seats))
                * Math.max(0, num(pricePerSeat)));
    }
    public static Object mountainCableCarTripBalance(Object seats,
                                        Object pricePerSeat,
                                        Object deposit) {
        return round2(Math.max(0,
                num(mountainCableCarTripTotal(seats, pricePerSeat))
                        - Math.max(0, num(deposit))));
    }
    public static Object beachVolleyballCourtTotal(Object passengers,
                                       Object passengerPrice,
                                       Object meals,
                                       Object mealPrice) {
        return round2(Math.max(0, (int) num(passengers))
                        * Math.max(0, num(passengerPrice))
                + Math.max(0, (int) num(meals))
                        * Math.max(0, num(mealPrice)));
    }
    public static Object beachVolleyballParticipantShare(Object passengers,
                                            Object passengerPrice,
                                            Object meals,
                                            Object mealPrice) {
        if (num(passengers) <= 0) return 0L;
        return round2(num(beachVolleyballCourtTotal(passengers, passengerPrice,
                meals, mealPrice)) / num(passengers));
    }
    public static Object voiceoverRecordingStudioTotal(Object amount,
                                     Object pricePerHour,
                                     Object courts) {
        return round2(Math.max(0, num(amount))
                * Math.max(0, num(pricePerHour))
                * Math.max(0, (int) num(courts)));
    }
    public static Object voiceoverRecordingStudioShare(Object amount,
                                     Object pricePerHour,
                                     Object courts) {
        if (num(courts) <= 0) return 0L;
        return round2(num(voiceoverRecordingStudioTotal(amount, pricePerHour,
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
    public static Object astrophotographyItemsMissing(Object items) {
        return leftTotals(items, "عدد", "جاهز",
                "count", "ready")[0];
    }
    public static Object astrophotographyKitPercent(Object items) {
        long[] t = leftTotals(items, "عدد", "جاهز",
                "count", "ready");
        return percent(t[1], t[2]);
    }
    public static Object silkEmbroideryThreadDrawersLeft(Object items) {
        return leftTotals(items, "أدراج", "مرتبة",
                "drawers", "sorted")[0];
    }
    public static Object silkEmbroideryThreadDrawersPercent(Object items) {
        long[] t = leftTotals(items, "أدراج", "مرتبة",
                "drawers", "sorted");
        return percent(t[1], t[2]);
    }
    public static Object paintingRestorationPasteTubesMissing(Object items) {
        return leftTotals(items, "عدد", "متوفر",
                "count", "available")[0];
    }
    public static Object paintingRestorationPasteTubesStockPercent(Object items) {
        long[] t = leftTotals(items, "عدد", "متوفر",
                "count", "available");
        return percent(t[1], t[2]);
    }
    public static Object constellationNamesMemorizationWordsLeft(Object items) {
        return leftTotals(items, "أسماء", "حفظت",
                "words", "mastered")[0];
    }
    public static Object constellationNamesMemorizationPercent(Object items) {
        long[] t = leftTotals(items, "أسماء", "حفظت",
                "words", "mastered");
        return percent(t[1], t[2]);
    }
    public static Object commemorativeCoinsLeft(Object items) {
        return leftTotals(items, "عملات", "مرتبة",
                "coins", "sorted")[0];
    }
    public static Object commemorativeCoinsPercent(Object items) {
        long[] t = leftTotals(items, "عملات", "مرتبة",
                "coins", "sorted");
        return percent(t[1], t[2]);
    }
    public static Object desertNightCampingItemsMissing(Object items) {
        return leftTotals(items, "عدد", "جاهز",
                "count", "ready")[0];
    }
    public static Object desertNightCampingKitPercent(Object items) {
        long[] t = leftTotals(items, "عدد", "جاهز",
                "count", "ready");
        return percent(t[1], t[2]);
    }
    public static Object solarIrrigationPumpChecksOverdue(Object items) {
        long count = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"أيام_باقية", "days_left", "30"},
                        {"تم", "done", "false"}}))
            if ((int) num(r.get("أيام_باقية")) < 0
                    && !truthy(r.get("تم"))) count++;
        return count;
    }
    public static Object solarIrrigationPumpCheckNext(Object items) {
        long best = Long.MAX_VALUE;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"أيام_باقية", "days_left", "30"},
                        {"تم", "done", "false"}}))
            if (!truthy(r.get("تم")))
                best = Math.min(best,
                        (int) num(r.get("أيام_باقية")));
        return best == Long.MAX_VALUE ? -1L : best;
    }
    public static Object androidCtComponents() {
        List<Object> out = new ArrayList<>();
        String[] names = {
            "رسم_ميزانية_إضاءة_مسرح_عرائس_ظل",
            "رسم_هدف_حفظ_أبيات_شعر_نبطي",
            "رسم_مؤشر_نضج_ثمار_مانجو_مزرعة",
            "رسم_ساعات_عزف_ربابة_وسمسمية",
            "منتقي_عرض_درج_فهرس_خرائط_أطلس",
            "منتقي_استدارة_بطاقة_دعوة_معرض_أزياء_تراثية",
            "منتقي_حشوة_صف_جدول_تدريب_رماية_قوس",
            "منتقي_حجم_أيقونة_شريط_رسم_خرائط_ذهنية",
            "حقل_رمز_مشغل_صيانة_أبراج_حمام_زاجل",
            "حقل_طول_لوح_تزلج_مائي_يدوي",
            "بطاقة_حصص_تعليم_مزمار_بلدي",
            "لوحة_تجهيز_عدة_تصوير_فلكي_ليلي",
            "بطاقة_استئجار_قاعة_بروفات_فرقة_نحاسية",
            "لوحة_تنظيم_أدراج_خيوط_تطريز_حريري",
            "بطاقة_ورش_حفر_خشب_أرابيسك",
            "لوحة_جرد_عبوات_معجون_ترميم_لوحات",
            "بطاقة_ورش_صناعة_عطور_طبيعية",
            "لوحة_متابعة_حفظ_أسماء_كوكبات_سماوية",
            "بطاقة_رحلة_تلفريك_جبلي",
            "لوحة_ترتيب_عملات_معدنية_تذكارية",
            "بطاقة_حجز_ملعب_كرة_طائرة_شاطئية",
            "لوحة_تجهيز_عدة_تخييم_صحراوي_ليلي",
            "بطاقة_حجز_استوديو_تسجيل_تعليق_صوتي",
            "لوحة_فحص_مضخات_ري_شمسية_حقلية"};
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
                "رسم_ميزانية_إضاءة_مسرح_عرائس_ظل", new String[][]{
                {"مبلغ", "amount", "0"}});
        double total = num(shadowPuppetLightingBudgetTotal(words));
        if (total <= 0)
            throw new RuntimeException(
                    "ميزانية أدوات إضاءة_عرائس_الظل بالصدف لازم إجمالي موجب");
        List<Map<String, Object>> out = new ArrayList<>();
        double cumulative = 0;
        for (Map<String, Object> r : words) {
            double count = num(r.get("مبلغ"));
            if (count < 0)
                throw new RuntimeException(
                        "مبلغ بند أدوات إضاءة_عرائس_الظل بالصدف ماينفعش سالباً");
            cumulative += count;
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("مبلغ", norm(count));
            e.put("إجمالي", norm(total));
            e.put("نسبة", shadowPuppetLightingBudgetShare(count, total));
            e.put("تراكمي", shadowPuppetLightingBudgetShare(cumulative, total));
            e.put("وصف", shadowPuppetLightingBudgetLabel(count, total));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateNabatiPoetryPages(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 10,
                "رسم_هدف_حفظ_أبيات_شعر_نبطي", new String[][]{
                {"هدف", "goal", "0"},
                {"أنجز", "done", "0"}})) {
            double goal = num(r.get("هدف"));
            double done = num(r.get("أنجز"));
            if (goal < 0 || done < 0)
                throw new RuntimeException(
                        "قيم هدف صفحات الشعر_النبطي وإنجازها ماينفعش تكون سالبة");
            if (goal == 0 && done == 0)
                throw new RuntimeException(
                        "عنصر صفحات الشعر_النبطي لازم قيمة موجبة على الأقل");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("هدف", norm(goal));
            e.put("أنجز", norm(done));
            e.put("فرق", nabati_poetryLinesDiff(goal, done));
            e.put("نسبة_انحراف", nabati_poetryLinesPercent(goal, done));
            e.put("اتجاه", nabati_poetryLinesDirection(goal, done));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateEveningAttention(
            Object value) {
        List<Map<String, Object>> words = namedItems(value, 2, 12,
                "رسم_مؤشر_نضج_ثمار_مانجو_مزرعة", new String[][]{
                {"مؤشر", "index", "0"}});
        double first = num(words.get(0).get("مؤشر"));
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : words) {
            double index = num(r.get("مؤشر"));
            if (index < 0 || index > 100)
                throw new RuntimeException(
                        "مؤشر النضج لازم 0..100");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("مؤشر", norm(index));
            e.put("تغير_عن_أول", mangoFarmRipenessGain(first, index));
            e.put("مستوى", mangoFarmRipenessLevel(index));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validatePlaying(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 10,
                "رسم_ساعات_عزف_ربابة_وسمسمية", new String[][]{
                {"ربابة", "rababa", "0"},
                {"سمسمية", "simsimiyya", "0"}})) {
            double playing = num(r.get("ربابة"));
            double notation = num(r.get("سمسمية"));
            if (playing < 0 || notation < 0)
                throw new RuntimeException(
                        "ساعات الربابة والسمسمية ماينفعش تكون سالبة");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("ربابة", norm(playing));
            e.put("سمسمية", norm(notation));
            e.put("مجموع", rababaSimsimiyyaPracticeDayTotal(playing, notation));
            e.put("حصة_ربابة", rababaPracticeShare(playing, notation));
            e.put("حالة", rababaSimsimiyyaPracticeDayState(playing, notation));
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
    private static List<Map<String, Object>> validateAstrophotographyBag(
            Object value) {
        return validateProgress(value, "لوحة_تجهيز_عدة_تصوير_فلكي_ليلي",
                "عدد", "جاهز", "count", "ready", "5",
                "عدد أغراض التصوير الفلكي لازم موجب والجاهز بين صفر والعدد");
    }
    private static List<Map<String, Object>> validateSilkEmbroideryThreadDrawers(
            Object value) {
        return validateProgress(value, "لوحة_تنظيم_أدراج_خيوط_تطريز_حريري",
                "أدراج", "مرتبة", "drawers", "sorted", "6",
                "أدراج خيوط التطريز الحريري لازم موجبة والمرتبة بين صفر وعددها");
    }
    private static List<Map<String, Object>> validatePaintingRestorationPasteTubes(
            Object value) {
        return validateProgress(value, "لوحة_جرد_عبوات_معجون_ترميم_لوحات",
                "عدد", "متوفر", "count", "available", "10",
                "عدد عبوات معجون الترميم لازم موجب والمتوفر بين صفر والعدد");
    }
    private static List<Map<String, Object>> validateConstellationNamesMemorization(
            Object value) {
        return validateProgress(value, "لوحة_متابعة_حفظ_أسماء_كوكبات_سماوية",
                "أسماء", "حفظت", "words", "mastered", "24",
                "أسماء الأسماء_كوكبات لازم موجبة والمحفوظة بين صفر وعددها");
    }
    private static List<Map<String, Object>> validateCommemorativeCoins(
            Object value) {
        return validateProgress(value, "لوحة_ترتيب_عملات_معدنية_تذكارية",
                "عملات", "مرتبة", "coins", "sorted", "20",
                "عملات معدنية تذكارية لازم موجبة والمرتبة بين صفر وعددها");
    }
    private static List<Map<String, Object>> validateDesertNightCampingKit(
            Object value) {
        return validateProgress(value, "لوحة_تجهيز_عدة_تخييم_صحراوي_ليلي",
                "عدد", "جاهز", "count", "ready", "8",
                "عدد أغراض التخييم الصحراوي لازم موجب والجاهز بين صفر والعدد");
    }
    private static List<Map<String, Object>> validateSolarIrrigationPumpCheck(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 24,
                "لوحة_فحص_مضخات_ري_شمسية_حقلية", new String[][]{
                {"أيام_باقية", "days_left", "90"},
                {"تم", "done", "false"}})) {
            int days = (int) num(r.get("أيام_باقية"));
            if (days < -365 || days > 730)
                throw new RuntimeException(
                        "أيام فحص المضخات الشمسية لازم -365..730");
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
    public static Object shadowPuppetLightingBudgetCostChart(ViewGroup parent,
                                                Object... args) {
        return chart(parent, args, "رسم_ميزانية_إضاءة_مسرح_عرائس_ظل",
                "schedule", "ميزانية أدوات إضاءة_عرائس_الظل بالصدف الشهرية", 260,
                SahlWaveCT::validateOilPaintBudget,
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
    public static Object shadowPuppetLightingBudgetValue(Object view) {
        return chartValue(view, "رسم_ميزانية_إضاءة_مسرح_عرائس_ظل",
                "قيمة_ميزانية_إضاءة_مسرح_عرائس_ظل");
    }
    public static Object updateShadowPuppetLightingBudget(Object view,
                                               Object data) {
        return chartUpdate(view, data, "رسم_ميزانية_إضاءة_مسرح_عرائس_ظل",
                "حدث_ميزانية_إضاءة_مسرح_عرائس_ظل", SahlWaveCT::validateOilPaintBudget);
    }
    public static Object shadowPuppetLightingBudgetBiggest(Object view) {
        return chartMetric(view, "رسم_ميزانية_إضاءة_مسرح_عرائس_ظل",
                "أكبر_بند_إضاءة_مسرح_عرائس_ظل", "نسبة", false);
    }

    public static Object nabatiPoetryGoalChart(ViewGroup parent,
                                            Object... args) {
        return chart(parent, args, "رسم_هدف_حفظ_أبيات_شعر_نبطي",
                "arrow_upward", "هدف صفحات ترجمة الشعر_النبطي", 260,
                SahlWaveCT::validateNabatiPoetryPages,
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
    public static Object nabatiPoetryGoalValue(Object view) {
        return chartValue(view, "رسم_هدف_حفظ_أبيات_شعر_نبطي",
                "قيمة_هدف_شعر_نبطي");
    }
    public static Object updateNabatiPoetryGoal(Object view, Object data) {
        return chartUpdate(view, data, "رسم_هدف_حفظ_أبيات_شعر_نبطي",
                "حدث_هدف_شعر_نبطي", SahlWaveCT::validateNabatiPoetryPages);
    }
    public static Object nabati_poetryLinesBest(Object view) {
        return chartMetric(view, "رسم_هدف_حفظ_أبيات_شعر_نبطي",
                "أكبر_فرق_نبطي", "فرق", false);
    }

    public static Object mangoFarmRipenessChart(ViewGroup parent,
                                                Object... args) {
        return chart(parent, args, "رسم_مؤشر_نضج_ثمار_مانجو_مزرعة",
                "bolt", "مؤشر نضج حديقة الشاي", 260,
                SahlWaveCT::validateEveningAttention,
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
    public static Object mangoFarmRipenessValue(Object view) {
        return chartValue(view, "رسم_مؤشر_نضج_ثمار_مانجو_مزرعة",
                "قيمة_نضج_ثمار_مانجو_مزرعة");
    }
    public static Object updateMangoFarmRipeness(Object view, Object data) {
        return chartUpdate(view, data, "رسم_مؤشر_نضج_ثمار_مانجو_مزرعة",
                "حدث_نضج_ثمار_مانجو_مزرعة", SahlWaveCT::validateEveningAttention);
    }
    public static Object mangoFarmRipenessTop(Object view) {
        return chartMetric(view, "رسم_مؤشر_نضج_ثمار_مانجو_مزرعة",
                "أعلى_نضج_ثمار_مانجو_مزرعة", "مؤشر", false);
    }

    public static Object rababaSimsimiyyaPracticeChart(ViewGroup parent,
                                            Object... args) {
        return chart(parent, args, "رسم_ساعات_عزف_ربابة_وسمسمية",
                "favorite", "ساعات الربابة والسمسمية", 260,
                SahlWaveCT::validatePlaying,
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
                        float playingW = (float) (num(
                                r.get("ربابة")) / max)
                                * (right - left);
                        float notationW = (float) (num(
                                r.get("سمسمية")) / max)
                                * (right - left);
                        Paint playing = paint(PALETTE[1], 1);
                        playing.setStyle(Paint.Style.FILL);
                        canvas.drawRoundRect(new RectF(left, y,
                                left + playingW, y + barH),
                                dp(c, 6), dp(c, 6), playing);
                        Paint notation = paint(PALETTE[0], 1);
                        notation.setStyle(Paint.Style.FILL);
                        canvas.drawRoundRect(new RectF(
                                left + playingW, y,
                                left + playingW + notationW,
                                y + barH), dp(c, 6), dp(c, 6),
                                notation);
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
    public static Object rababaSimsimiyyaPracticeValue(Object view) {
        return chartValue(view, "رسم_ساعات_عزف_ربابة_وسمسمية",
                "قيمة_ربابة_وسمسمية_يوم");
    }
    public static Object updateRababaSimsimiyyaPractice(Object view, Object data) {
        return chartUpdate(view, data, "رسم_ساعات_عزف_ربابة_وسمسمية",
                "حدث_ربابة_وسمسمية", SahlWaveCT::validatePlaying);
    }
    public static Object rababaSimsimiyyaPracticePeakDay(Object view) {
        return chartMetric(view, "رسم_ساعات_عزف_ربابة_وسمسمية",
                "أعلى_ربابة_وسمسمية_يوم", "مجموع", false);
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
    public static Object atlasMapsIndexDrawerWidthPicker(ViewGroup parent,
                                               Object... args) {
        return optionPicker(parent, args, "منتقي_عرض_درج_فهرس_خرائط_أطلس",
                "tune", ATLAS_MAPS_INDEX_DRAWER_WIDTHS);
    }
    public static Object atlasMapsIndexDrawerWidthValue(Object view) {
        return optionValue(view, "منتقي_عرض_درج_فهرس_خرائط_أطلس",
                "قيمة_عرض_فهرس_خرائط_أطلس");
    }
    public static Object setAtlasMapsIndexDrawerWidth(Object view,
                                            Object value) {
        return setOption(view, "منتقي_عرض_درج_فهرس_خرائط_أطلس",
                "عين_عرض_فهرس_خرائط_أطلس", ATLAS_MAPS_INDEX_DRAWER_WIDTHS, value);
    }
    public static Object atlasMapsIndexDrawerWidthOf(Object view) {
        return atlasMapsIndexDrawerWidthDp(atlasMapsIndexDrawerWidthValue(view));
    }
    public static Object heritageFashionInvitationRadiusPicker(ViewGroup parent,
                                            Object... args) {
        return optionPicker(parent, args, "منتقي_استدارة_بطاقة_دعوة_معرض_أزياء_تراثية",
                "menu", HERITAGE_FASHION_INVITATION_RADII);
    }
    public static Object heritageFashionInvitationRadiusValue(Object view) {
        return optionValue(view, "منتقي_استدارة_بطاقة_دعوة_معرض_أزياء_تراثية",
                "قيمة_استدارة_بطاقة_دعوة_معرض_أزياء");
    }
    public static Object setHeritageFashionInvitationRadius(Object view, Object value) {
        return setOption(view, "منتقي_استدارة_بطاقة_دعوة_معرض_أزياء_تراثية",
                "عين_استدارة_بطاقة_دعوة_معرض_أزياء", HERITAGE_FASHION_INVITATION_RADII, value);
    }
    public static Object heritageFashionInvitationRadiusOf(Object view) {
        return heritageFashionInvitationRadiusDp(heritageFashionInvitationRadiusValue(view));
    }
    public static Object archeryTrainingScheduleRowPaddingPicker(ViewGroup parent,
                                           Object... args) {
        return optionPicker(parent, args, "منتقي_حشوة_صف_جدول_تدريب_رماية_قوس",
                "apps", ARCHERY_TRAINING_SCHEDULE_ROW_PADDINGS);
    }
    public static Object archeryTrainingScheduleRowPaddingValue(Object view) {
        return optionValue(view, "منتقي_حشوة_صف_جدول_تدريب_رماية_قوس",
                "قيمة_حشوة_صف_جدول_تدريب_رماية_قوس");
    }
    public static Object setArcheryTrainingScheduleRowPadding(Object view, Object value) {
        return setOption(view, "منتقي_حشوة_صف_جدول_تدريب_رماية_قوس",
                "عين_حشوة_صف_جدول_تدريب_رماية_قوس", ARCHERY_TRAINING_SCHEDULE_ROW_PADDINGS, value);
    }
    public static Object archeryTrainingScheduleRowPaddingOf(Object view) {
        return archeryTrainingScheduleRowPaddingDp(archeryTrainingScheduleRowPaddingValue(view));
    }
    public static Object mindMapToolbarIconSizePicker(ViewGroup parent,
                                             Object... args) {
        return optionPicker(parent, args, "منتقي_حجم_أيقونة_شريط_رسم_خرائط_ذهنية",
                "menu", MIND_MAP_TOOLBAR_ICON_SIZES);
    }
    public static Object mindMapToolbarIconSizeValue(Object view) {
        return optionValue(view, "منتقي_حجم_أيقونة_شريط_رسم_خرائط_ذهنية",
                "قيمة_حجم_أيقونة_شريط_رسم_خرائط_ذهنية");
    }
    public static Object setMindMapToolbarIconSize(Object view, Object value) {
        return setOption(view, "منتقي_حجم_أيقونة_شريط_رسم_خرائط_ذهنية",
                "عين_حجم_أيقونة_شريط_رسم_خرائط_ذهنية", MIND_MAP_TOOLBAR_ICON_SIZES, value);
    }
    public static Object mindMapToolbarIconSizeOf(Object view) {
        return mindMapToolbarIconSizeDp(mindMapToolbarIconSizeValue(view));
    }

    // ---------------- حقول ----------------
    public static Object carrierPigeonTowerServiceCodeInput(ViewGroup parent,
                                             Object... args) {
        String kind = "حقل_رمز_مشغل_صيانة_أبراج_حمام_زاجل";
        arity(args, 1, 3, kind);
        Object[] cb = new Object[1];
        Object[] rest = splitCb(args, cb);
        String title = text(rest[0]);
        String raw = rest.length > 1 && rest[1] != null
                ? text(rest[1]) : "";
        String value = raw.isEmpty() ? ""
                : text(normalizeCarrierPigeonTowerServiceCode(raw));
        if (!raw.isEmpty() && value.isEmpty())
            throw new RuntimeException(
                    "رمز مشغل صيانة أبراج الحمام الزاجل لازم بصيغة ABC123");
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
                    : text(normalizeCarrierPigeonTowerServiceCode(typed));
            if (!typed.isEmpty() && normalized.isEmpty()) {
                status.setText("الصيغة لازم ABC123");
                return;
            }
            setValue(m, "value", normalized);
        });
        return box;
    }
    public static Object carrierPigeonTowerServiceCodeValue(Object view) {
        return handle(view, "حقل_رمز_مشغل_صيانة_أبراج_حمام_زاجل",
                "قيمة_رمز_مشغل_صيانة_أبراج_حمام_زاجل").get("value");
    }
    public static Object setCarrierPigeonTowerServiceCode(Object view, Object value) {
        Map<String, Object> m = handle(view, "حقل_رمز_مشغل_صيانة_أبراج_حمام_زاجل",
                "عين_رمز_مشغل_صيانة_أبراج_حمام_زاجل");
        String raw = text(value);
        String normalized = raw.isEmpty() ? ""
                : text(normalizeCarrierPigeonTowerServiceCode(raw));
        if (!raw.isEmpty() && normalized.isEmpty())
            throw new RuntimeException(
                    "رمز مشغل صيانة أبراج الحمام الزاجل لازم بصيغة ABC123");
        setValue(m, "value", normalized);
        return normalized;
    }
    public static Object carrierPigeonTowerServiceCodeValid(Object view) {
        return isValidCarrierPigeonTowerServiceCode(carrierPigeonTowerServiceCodeValue(view));
    }
    private static Object parseWakeboardLength(Object value) {
        if (value == null || text(value).trim().isEmpty())
            return null;
        String s = arabicDigits(text(value).trim());
        if (!s.matches("\\d+(\\.\\d+)?"))
            throw new RuntimeException(
                    "طول لوح التزلج المائي لازم رقماً بين 80 و200");
        double v = num(value);
        if (v < 80 || v > 200)
            throw new RuntimeException(
                    "طول لوح التزلج المائي اليدوي لازم 80..200");
        return norm(v);
    }
    private static Map<String, Object> wakeboardLengthDict(Object v) {
        Map<String, Object> out = new LinkedHashMap<>();
        if (v == null) {
            out.put("قيمة", null);
            out.put("وصف", "غير محسوبة");
            out.put("باقي", null);
            out.put("مدخلة", false);
        } else {
            out.put("قيمة", v);
            out.put("وصف", wakeboardLengthLabel(v));
            out.put("باقي", wakeboardLengthLeft(v));
            out.put("مدخلة", true);
        }
        return out;
    }
    public static Object wakeboardLengthInput(ViewGroup parent,
                                              Object... args) {
        String kind = "حقل_طول_لوح_تزلج_مائي_يدوي";
        arity(args, 1, 3, kind);
        Object[] cb = new Object[1];
        Object[] rest = splitCb(args, cb);
        String title = text(rest[0]);
        Object value = rest.length > 1
                ? parseWakeboardLength(rest[1]) : null;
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
                + text(wakeboardLengthDict(value).get("وصف"))
                + " — عرض يدوي، مش قياس تلقائي", 13f,
                SahlUI.TEXT_DIM, false);
        content.addView(status, SahlUI.lp(content, 2));
        m.put("__redraw", (Runnable) () -> {
            Object v = m.get("value");
            String s = v == null ? "" : text(v);
            if (!input.getText().toString().equals(s))
                input.setText(s);
            status.setText("الوصف: "
                    + text(wakeboardLengthDict(v).get("وصف"))
                    + " — عرض يدوي، مش قياس تلقائي");
        });
        actionButton(content, "تأكيد العرض", true, () -> {
            try {
                Object parsed = parseWakeboardLength(
                        input.getText().toString());
                Object old = m.get("value");
                if (old == null ? parsed != null
                        : !old.equals(parsed)) {
                    m.put("value", parsed);
                    redraw(m);
                    fire(m, wakeboardLengthDict(parsed));
                }
            } catch (RuntimeException e) {
                status.setText(e.getMessage());
            }
        });
        return box;
    }
    public static Object wakeboardLengthValue(Object view) {
        return wakeboardLengthDict(handle(view, "حقل_طول_لوح_تزلج_مائي_يدوي",
                "قيمة_طول_لوح_تزلج_مائي").get("value"));
    }
    public static Object setWakeboardLength(Object view, Object value) {
        Map<String, Object> m = handle(view, "حقل_طول_لوح_تزلج_مائي_يدوي",
                "عين_طول_لوح_تزلج_مائي");
        Object parsed = parseWakeboardLength(value);
        Object old = m.get("value");
        if (old == null ? parsed != null : !old.equals(parsed)) {
            m.put("value", parsed);
            redraw(m);
            fire(m, wakeboardLengthDict(parsed));
        }
        return wakeboardLengthDict(parsed);
    }
    public static Object wakeboardLengthLabelOf(Object view) {
        return wakeboardLengthValue(view) instanceof Map
                ? ((Map<?, ?>) wakeboardLengthValue(view)).get("وصف")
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


    public static Object astrophotographyKitBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_تجهيز_عدة_تصوير_فلكي_ليلي",
                "apps", "تجهيز عدة تصوير فلكي ليلي",
                SahlWaveCT::validateAstrophotographyBag,
                items -> "ناقص: " + text(astrophotographyItemsMissing(items)) + " غرض — جاهز " + text(astrophotographyKitPercent(items)) + "%",
                item -> text(item.get("جاهز")) + "/" + text(item.get("عدد")),
                "جهز غرض",
                item -> item.put("جاهز", (long) Math.min(
                        (int) num(item.get("عدد")),
                        (int) num(item.get("جاهز")) + 1)));
    }
    public static Object astrophotographyKitValue(Object view) {
        return boardValue(view, "لوحة_تجهيز_عدة_تصوير_فلكي_ليلي", "قيمة_عدة_تصوير_فلكي_ليلي");
    }
    public static Object prepareAstrophotographyItem(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_تجهيز_عدة_تصوير_فلكي_ليلي", "جهز_غرض_تصوير_فلكي",
                "جاهز", "عدد", SahlWaveCT::validateAstrophotographyBag);
    }
    public static Object astrophotographyKitMissingOf(Object view) {
        return astrophotographyItemsMissing(chartRows(handle(view,
                "لوحة_تجهيز_عدة_تصوير_فلكي_ليلي", "ناقص_عدة_تصوير_فلكي_ليلي_لوحة")));
    }

    public static Object silkEmbroideryThreadDrawersBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_تنظيم_أدراج_خيوط_تطريز_حريري",
                "home", "تنظيم أدراج خيوط تطريز حريري",
                SahlWaveCT::validateSilkEmbroideryThreadDrawers,
                items -> "باقي: " + text(silkEmbroideryThreadDrawersLeft(items)) + " رف — مرتب " + text(silkEmbroideryThreadDrawersPercent(items)) + "%",
                item -> text(item.get("مرتبة")) + "/" + text(item.get("أدراج")),
                "رتب رف",
                item -> item.put("مرتبة", (long) Math.min(
                        (int) num(item.get("أدراج")),
                        (int) num(item.get("مرتبة")) + 1)));
    }
    public static Object silkEmbroideryThreadDrawersValue(Object view) {
        return boardValue(view, "لوحة_تنظيم_أدراج_خيوط_تطريز_حريري", "قيمة_أدراج_خيوط_حريرية");
    }
    public static Object sortSilkEmbroideryThreadDrawers(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_تنظيم_أدراج_خيوط_تطريز_حريري", "رتب_درج_خيوط_حريرية",
                "مرتبة", "أدراج", SahlWaveCT::validateSilkEmbroideryThreadDrawers);
    }
    public static Object silkEmbroideryThreadDrawersLeftOf(Object view) {
        return silkEmbroideryThreadDrawersLeft(chartRows(handle(view,
                "لوحة_تنظيم_أدراج_خيوط_تطريز_حريري", "باقي_أدراج_خيوط_حريرية_لوحة")));
    }

    public static Object paintingRestorationPasteTubesBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_جرد_عبوات_معجون_ترميم_لوحات",
                "edit", "جرد عبوات معجون ترميم لوحات",
                SahlWaveCT::validatePaintingRestorationPasteTubes,
                items -> "ناقص: " + text(paintingRestorationPasteTubesMissing(items)) + " لون — متوفر " + text(paintingRestorationPasteTubesStockPercent(items)) + "%",
                item -> text(item.get("متوفر")) + "/" + text(item.get("عدد")),
                "وفر لون",
                item -> item.put("متوفر", (long) Math.min(
                        (int) num(item.get("عدد")),
                        (int) num(item.get("متوفر")) + 1)));
    }
    public static Object paintingRestorationPasteTubesValue(Object view) {
        return boardValue(view, "لوحة_جرد_عبوات_معجون_ترميم_لوحات", "قيمة_عبوات_معجون_ترميم");
    }
    public static Object stockPaintingRestorationPasteTubes(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_جرد_عبوات_معجون_ترميم_لوحات", "وفر_عبوة_معجون_ترميم",
                "متوفر", "عدد", SahlWaveCT::validatePaintingRestorationPasteTubes);
    }
    public static Object paintingRestorationPasteTubesMissingOf(Object view) {
        return paintingRestorationPasteTubesMissing(chartRows(handle(view,
                "لوحة_جرد_عبوات_معجون_ترميم_لوحات", "ناقص_عبوات_معجون_ترميم_لوحة")));
    }

    public static Object constellationNamesMemorizationBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_متابعة_حفظ_أسماء_كوكبات_سماوية",
                "apps", "متابعة تدريب حفظ أسماء كوكبات",
                SahlWaveCT::validateConstellationNamesMemorization,
                items -> "باقي: " + text(constellationNamesMemorizationWordsLeft(items)) + " كلمة — حفظت " + text(constellationNamesMemorizationPercent(items)) + "%",
                item -> text(item.get("حفظت")) + "/" + text(item.get("أسماء")),
                "احفظ صف",
                item -> item.put("حفظت", (long) Math.min(
                        (int) num(item.get("أسماء")),
                        (int) num(item.get("حفظت")) + 1)));
    }
    public static Object constellationNamesMemorizationValue(Object view) {
        return boardValue(view, "لوحة_متابعة_حفظ_أسماء_كوكبات_سماوية", "قيمة_حفظ_أسماء_كوكبات");
    }
    public static Object advanceConstellationNamesMemorizationWord(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_متابعة_حفظ_أسماء_كوكبات_سماوية", "تقدم_اسم_كوكبة",
                "حفظت", "أسماء", SahlWaveCT::validateConstellationNamesMemorization);
    }
    public static Object constellationNamesMemorizationLeftOf(Object view) {
        return constellationNamesMemorizationWordsLeft(chartRows(handle(view,
                "لوحة_متابعة_حفظ_أسماء_كوكبات_سماوية", "باقي_أسماء_كوكبات_لوحة")));
    }

    public static Object commemorativeCoinsBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_ترتيب_عملات_معدنية_تذكارية",
                "favorite", "ترتيب عملات معدنية تذكارية",
                SahlWaveCT::validateCommemorativeCoins,
                items -> "باقي: " + text(commemorativeCoinsLeft(items)) + " بطاقة — مرتب " + text(commemorativeCoinsPercent(items)) + "%",
                item -> text(item.get("مرتبة")) + "/" + text(item.get("عملات")),
                "رتب بطاقة",
                item -> item.put("مرتبة", (long) Math.min(
                        (int) num(item.get("عملات")),
                        (int) num(item.get("مرتبة")) + 1)));
    }
    public static Object commemorativeCoinsValue(Object view) {
        return boardValue(view, "لوحة_ترتيب_عملات_معدنية_تذكارية", "قيمة_عملات_معدنية_تذكارية");
    }
    public static Object sortCommemorativeCoins(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_ترتيب_عملات_معدنية_تذكارية", "رتب_عملة_معدنية_تذكارية",
                "مرتبة", "عملات", SahlWaveCT::validateCommemorativeCoins);
    }
    public static Object commemorativeCoinsLeftOf(Object view) {
        return commemorativeCoinsLeft(chartRows(handle(view,
                "لوحة_ترتيب_عملات_معدنية_تذكارية", "باقي_عملات_معدنية_تذكارية_لوحة")));
    }

    public static Object desertNightCampingKitBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_تجهيز_عدة_تخييم_صحراوي_ليلي",
                "bolt", "تجهيز عدة تخييم صحراوي ليلي ",
                SahlWaveCT::validateDesertNightCampingKit,
                items -> "ناقص: " + text(desertNightCampingItemsMissing(items)) + " غرض — جاهز " + text(desertNightCampingKitPercent(items)) + "%",
                item -> text(item.get("جاهز")) + "/" + text(item.get("عدد")),
                "جهز غرض",
                item -> item.put("جاهز", (long) Math.min(
                        (int) num(item.get("عدد")),
                        (int) num(item.get("جاهز")) + 1)));
    }
    public static Object desertNightCampingKitValue(Object view) {
        return boardValue(view, "لوحة_تجهيز_عدة_تخييم_صحراوي_ليلي", "قيمة_عدة_تخييم_صحراوي_ليلي");
    }
    public static Object prepareDesertNightCampingItem(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_تجهيز_عدة_تخييم_صحراوي_ليلي", "جهز_غرض_تخييم_صحراوي",
                "جاهز", "عدد", SahlWaveCT::validateDesertNightCampingKit);
    }
    public static Object desertNightCampingKitMissingOf(Object view) {
        return desertNightCampingItemsMissing(chartRows(handle(view,
                "لوحة_تجهيز_عدة_تخييم_صحراوي_ليلي", "ناقص_عدة_تخييم_صحراوي_ليلي_لوحة")));
    }

    public static Object solarIrrigationPumpCheckBoard(ViewGroup parent,
                                            Object... args) {
        return board(parent, args, "لوحة_فحص_مضخات_ري_شمسية_حقلية",
                "build", "فحص مضخات ري شمسية حقلية",
                SahlWaveCT::validateSolarIrrigationPumpCheck,
                items -> "متأخرة: "
                        + text(solarIrrigationPumpChecksOverdue(items))
                        + " — الأقرب بعد "
                        + text(solarIrrigationPumpCheckNext(items)) + " يوم",
                item -> truthy(item.get("تم")) ? "تم"
                        : "باقي " + text(item.get("أيام_باقية"))
                                + " يوم",
                "بدل حالة",
                item -> item.put("تم", !truthy(item.get("تم"))));
    }
    public static Object solarIrrigationPumpCheckValue(Object view) {
        return boardValue(view, "لوحة_فحص_مضخات_ري_شمسية_حقلية",
                "قيمة_لوحة_مضخات_شمسية");
    }
    public static Object toggleSolarIrrigationPumpCheckDone(Object view,
                                             Object itemName) {
        return boardToggle(view, itemName,
                "لوحة_فحص_مضخات_ري_شمسية_حقلية", "بدل_تم_فحص_مضخة",
                SahlWaveCT::validateSolarIrrigationPumpCheck);
    }
    public static Object solarIrrigationPumpCheckOverdueOf(Object view) {
        return solarIrrigationPumpChecksOverdue(chartRows(handle(view,
                "لوحة_فحص_مضخات_ري_شمسية_حقلية",
                "متأخرات_فحص_مضخةات_لوحة")));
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
            case "بطاقة_حصص_تعليم_مزمار_بلدي":
                if (num(s.get("حصص")) <= 0)
                    throw new RuntimeException(
                            "حصص المزمار البلدي لازم تكون موجبة");
                if (num(s.get("حضر")) < 0
                        || num(s.get("حضر")) > num(s.get("حصص")))
                    throw new RuntimeException(
                            "حصص المزمار البلدي المحضورة لازم بين صفر والكل");
                if (num(s.get("سعر")) < 0)
                    throw new RuntimeException(
                            "سعر حصص المزمار البلدي ماينفعش سالباً");
                break;
            case "بطاقة_استئجار_قاعة_بروفات_فرقة_نحاسية":
                if (num(s.get("ساعات")) < 1
                        || num(s.get("ساعات")) > 12)
                    throw new RuntimeException(
                            "ساعات استئجار قاعة بروفات الفرقة النحاسية لازم 1..12");
                if (num(s.get("سعر_ساعة")) < 0
                        || num(s.get("قاعات")) <= 0)
                    throw new RuntimeException(
                            "سعر عرض القاعة بروفات فرقة نحاسية وعدد القاعات لازم موجبين");
                break;
            case "بطاقة_ورش_حفر_خشب_أرابيسك":
                if (num(s.get("حصص")) <= 0)
                    throw new RuntimeException(
                            "ورش حفر الأرابيسك لازم تكون موجبة");
                if (num(s.get("حضر")) < 0
                        || num(s.get("حضر"))
                                > num(s.get("حصص")))
                    throw new RuntimeException(
                            "ورش حفر الأرابيسك المحضورة لازم بين صفر والكل");
                if (num(s.get("سعر")) < 0)
                    throw new RuntimeException(
                            "سعر ورش حفر الأرابيسك ماينفعش سالباً");
                break;
            case "بطاقة_ورش_صناعة_عطور_طبيعية":
                if (num(s.get("حصص")) <= 0)
                    throw new RuntimeException(
                            "ورش العطور الطبيعية لازم تكون موجبة");
                if (num(s.get("حضر")) < 0
                        || num(s.get("حضر"))
                                > num(s.get("حصص")))
                    throw new RuntimeException(
                            "ورش العطور الطبيعية المحضورة لازم بين صفر والكل");
                if (num(s.get("سعر")) < 0)
                    throw new RuntimeException(
                            "سعر ورش العطور الطبيعية ماينفعش سالباً");
                break;
            case "بطاقة_رحلة_تلفريك_جبلي":
                if (num(s.get("أشخاص")) < 1
                        || num(s.get("أشخاص")) > 30)
                    throw new RuntimeException(
                            "ركاب رحلة التلفريك الجبلي لازم 1..30");
                if (num(s.get("سعر_شخص")) < 0)
                    throw new RuntimeException(
                            "سعر شخص رحلة المركب الشراعي ماينفعش سالباً");
                if (num(s.get("عربون")) < 0
                        || num(s.get("عربون")) > num(
                                mountainCableCarTripTotal(
                                        s.get("أشخاص"),
                                        s.get("سعر_شخص"))))
                    throw new RuntimeException(
                            "عربون رحلة المركب الشراعي لازم بين صفر والإجمالي");
                break;
            case "بطاقة_حجز_ملعب_كرة_طائرة_شاطئية":
                if (num(s.get("مشاركون")) < 1
                        || num(s.get("مشاركون")) > 40)
                    throw new RuntimeException(
                            "مشاركو صالة الكرة الطائرة لازم 1..40");
                if (num(s.get("سعر_مشارك")) < 0
                        || num(s.get("جلسات")) < 0
                        || num(s.get("سعر_جلسة")) < 0)
                    throw new RuntimeException(
                            "أسعار صالة الكرة الطائرة وجلساتها ماينفعش سالبة");
                break;
            case "بطاقة_حجز_استوديو_تسجيل_تعليق_صوتي":
                if (num(s.get("ساعات")) < 1
                        || num(s.get("ساعات")) > 8)
                    throw new RuntimeException(
                            "ساعات حجز استوديو التعليق الصوتي لازم 1..8");
                if (num(s.get("سعر_ساعة")) < 0
                        || num(s.get("ملاعب")) <= 0)
                    throw new RuntimeException(
                            "سعر ساعة كرة اليد وعدد الملاعب لازم موجبين");
                break;
            default:
                break;
        }
    }

    private static Map<String, Object> baladiMizmarLessonsValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("حصص", (long) (int) num(s.get("حصص")));
        out.put("حضر", (long) (int) num(s.get("حضر")));
        out.put("باقية", baladiMizmarLessonsSessionsLeft(s.get("حصص"),
                s.get("حضر")));
        out.put("سعر_حصة", baladiMizmarLessonsSessionPrice(s.get("سعر"),
                s.get("حصص")));
        out.put("نسبة", percent(num(s.get("حضر")),
                num(s.get("حصص"))));
        return out;
    }
    public static Object baladiMizmarLessonsCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_حصص_تعليم_مزمار_بلدي",
                "edit",
                new String[]{"حصص", "حضر", "سعر"},
                new Object[]{10L, 0L, 0L},
                SahlWaveCT::baladiMizmarLessonsValueOf,
                (s, v) -> new String[]{
                    "حضر " + text(v.get("حضر")) + " من "
                            + text(v.get("حصص")) + " لقاء",
                    "باقي " + text(v.get("باقية"))
                            + " درس — سعر الدرس "
                            + text(v.get("سعر_حصة")) + " ج.م"},
                "نسبة", "احضر حصة مزمار بلدي",
                incrementField("حضر", "حصص"), false);
    }
    public static Object baladiMizmarLessonsValue(Object view) {
        return baladiMizmarLessonsValueOf(cardState(handle(view,
                "بطاقة_حصص_تعليم_مزمار_بلدي", "قيمة_حصص_تعليم_مزمار_بلدي")));
    }
    public static Object attendBaladiMizmarLessons(Object view) {
        return cardAct(view, "بطاقة_حصص_تعليم_مزمار_بلدي",
                "احضر_حصة_مزمار_بلدي", SahlWaveCT::baladiMizmarLessonsValueOf,
                incrementField("حضر", "حصص"), false);
    }
    public static Object baladiMizmarLessonsLeftOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_حصص_تعليم_مزمار_بلدي", "باقي_مزمار_بلدي_بطاقة"));
        return baladiMizmarLessonsSessionsLeft(s.get("حصص"), s.get("حضر"));
    }

    private static Map<String, Object> brassBandRehearsalHallValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("ساعات", (long) (int) num(s.get("ساعات")));
        out.put("قاعات", (long) (int) num(s.get("قاعات")));
        out.put("إجمالي", brassBandRehearsalHallTotal(s.get("ساعات"),
                s.get("سعر_ساعة"), s.get("قاعات")));
        out.put("نصيب_استوديو", brassBandRehearsalHallShare(s.get("ساعات"),
                s.get("سعر_ساعة"), s.get("قاعات")));
        out.put("جاهز", truthy(s.get("جاهز")));
        return out;
    }
    public static Object brassBandRehearsalHallCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_استئجار_قاعة_بروفات_فرقة_نحاسية",
                "bolt",
                new String[]{"ساعات", "سعر_ساعة", "قاعات", "جاهز"},
                new Object[]{2L, 0L, 1L, false},
                SahlWaveCT::brassBandRehearsalHallValueOf,
                (s, v) -> new String[]{
                    text(v.get("قاعات")) + " قاعة بروفات فرقة نحاسية لمدة "
                            + text(v.get("ساعات")) + " قراءةة",
                    "الإجمالي " + text(v.get("إجمالي"))
                            + " ج.م — نصيب القاعة بروفات فرقة نحاسية "
                            + text(v.get("نصيب_استوديو")) + " ج.م",
                    truthy(v.get("جاهز")) ? "جاهز" : "مش جاهز"},
                null, "بدل جاهزية القاعة بروفات فرقة نحاسية",
                toggleField("جاهز"), true);
    }
    public static Object brassBandRehearsalHallValue(Object view) {
        return brassBandRehearsalHallValueOf(cardState(handle(view,
                "بطاقة_استئجار_قاعة_بروفات_فرقة_نحاسية", "قيمة_قاعة_بروفات_فرقة_نحاسية")));
    }
    public static Object toggleBrassBandRehearsalHallReady(Object view) {
        return cardAct(view, "بطاقة_استئجار_قاعة_بروفات_فرقة_نحاسية",
                "بدل_جاهزية_قاعة_بروفات", SahlWaveCT::brassBandRehearsalHallValueOf,
                toggleField("جاهز"), true);
    }
    public static Object brassBandRehearsalHallTotalOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_استئجار_قاعة_بروفات_فرقة_نحاسية", "إجمالي_قاعة_بروفات_بطاقة"));
        return brassBandRehearsalHallTotal(s.get("ساعات"), s.get("سعر_ساعة"),
                s.get("قاعات"));
    }

    private static Map<String, Object> arabesqueWoodCarvingValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("حصص", (long) (int) num(s.get("حصص")));
        out.put("حضر", (long) (int) num(s.get("حضر")));
        out.put("باقية", arabesqueWoodCarvingLeft(s.get("حصص"),
                s.get("حضر")));
        out.put("سعر_الدرس", arabesqueWoodCarvingPrice(s.get("سعر"),
                s.get("حصص")));
        out.put("نسبة", percent(num(s.get("حضر")),
                num(s.get("حصص"))));
        return out;
    }
    public static Object arabesqueWoodCarvingCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_ورش_حفر_خشب_أرابيسك",
                "apps",
                new String[]{"حصص", "حضر", "سعر"},
                new Object[]{24L, 0L, 0L},
                SahlWaveCT::arabesqueWoodCarvingValueOf,
                (s, v) -> new String[]{
                    "حضر " + text(v.get("حضر")) + " من "
                            + text(v.get("حصص")) + " حصة",
                    "باقي " + text(v.get("باقية"))
                            + " حصة — سعر الحصة "
                            + text(v.get("سعر_الدرس")) + " ج.م"},
                "نسبة", "احضر درس حفر أرابيسك",
                incrementField("حضر", "حصص"), false);
    }
    public static Object arabesqueWoodCarvingValue(Object view) {
        return arabesqueWoodCarvingValueOf(cardState(handle(view,
                "بطاقة_ورش_حفر_خشب_أرابيسك", "قيمة_ورش_حفر_أرابيسك")));
    }
    public static Object attendArabesqueWoodCarvingLesson(Object view) {
        return cardAct(view, "بطاقة_ورش_حفر_خشب_أرابيسك",
                "احضر_ورشة_حفر_أرابيسك", SahlWaveCT::arabesqueWoodCarvingValueOf,
                incrementField("حضر", "حصص"), false);
    }
    public static Object arabesqueWoodCarvingLeftOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_ورش_حفر_خشب_أرابيسك",
                "باقي_ورش_حفر_أرابيسك_بطاقة"));
        return arabesqueWoodCarvingLeft(s.get("حصص"), s.get("حضر"));
    }

    private static Map<String, Object> naturalPerfumeValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("حصص", (long) (int) num(s.get("حصص")));
        out.put("حضر", (long) (int) num(s.get("حضر")));
        out.put("باقية", naturalPerfumeWorkshopsLeft(s.get("حصص"),
                s.get("حضر")));
        out.put("سعر_ورشة_عطور_طبيعية", naturalPerfumeWorkshopPrice(s.get("سعر"),
                s.get("حصص")));
        out.put("نسبة", percent(num(s.get("حضر")),
                num(s.get("حصص"))));
        return out;
    }
    public static Object naturalPerfumeWorkshopCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_ورش_صناعة_عطور_طبيعية",
                "apps",
                new String[]{"حصص", "حضر", "سعر"},
                new Object[]{20L, 0L, 0L},
                SahlWaveCT::naturalPerfumeValueOf,
                (s, v) -> new String[]{
                    "لعب " + text(v.get("حضر")) + " من "
                            + text(v.get("حصص")) + " مباراة",
                    "باقي " + text(v.get("باقية"))
                            + " حصة — سعر الحصة "
                            + text(v.get("سعر_ورشة_عطور_طبيعية")) + " ج.م"},
                "نسبة", "احضر ورشة عطور طبيعية",
                incrementField("حضر", "حصص"), false);
    }
    public static Object naturalPerfumeValue(Object view) {
        return naturalPerfumeValueOf(cardState(handle(view,
                "بطاقة_ورش_صناعة_عطور_طبيعية", "قيمة_ورش_صناعة_عطور_طبيعية")));
    }
    public static Object attendNaturalPerfumeWorkshop(Object view) {
        return cardAct(view, "بطاقة_ورش_صناعة_عطور_طبيعية",
                "احضر_ورشة_عطور_طبيعية", SahlWaveCT::naturalPerfumeValueOf,
                incrementField("حضر", "حصص"), false);
    }
    public static Object naturalPerfumeLeftOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_ورش_صناعة_عطور_طبيعية",
                "باقي_ورش_صناعة_عطور_طبيعية_بطاقة"));
        return naturalPerfumeWorkshopsLeft(s.get("حصص"), s.get("حضر"));
    }

    private static Map<String, Object> mountainCableCarTripValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("أشخاص", (long) (int) num(s.get("أشخاص")));
        out.put("إجمالي", mountainCableCarTripTotal(s.get("أشخاص"),
                s.get("سعر_شخص")));
        out.put("عربون", norm(num(s.get("عربون"))));
        out.put("باقي", mountainCableCarTripBalance(s.get("أشخاص"),
                s.get("سعر_شخص"), s.get("عربون")));
        out.put("نسبة_عربون", percent(num(s.get("عربون")),
                num(mountainCableCarTripTotal(s.get("أشخاص"),
                        s.get("سعر_شخص")))));
        out.put("مؤكد", truthy(s.get("مؤكد")));
        return out;
    }
    public static Object mountainCableCarTripCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_رحلة_تلفريك_جبلي",
                "home",
                new String[]{"أشخاص", "سعر_شخص", "عربون", "مؤكد"},
                new Object[]{4L, 0L, 0L, false},
                SahlWaveCT::mountainCableCarTripValueOf,
                (s, v) -> new String[]{
                    text(v.get("أشخاص")) + " شخص — الإجمالي "
                            + text(v.get("إجمالي")) + " ج.م",
                    "عربون " + text(v.get("عربون"))
                            + " ج.م — باقي " + text(v.get("باقي"))
                            + " ج.م",
                    truthy(v.get("مؤكد")) ? "مؤكد" : "مش مؤكد"},
                "نسبة_عربون", "بدل تأكيد المركب الشراعي",
                toggleField("مؤكد"), true);
    }
    public static Object mountainCableCarTripValue(Object view) {
        return mountainCableCarTripValueOf(cardState(handle(view,
                "بطاقة_رحلة_تلفريك_جبلي", "قيمة_تلفريك_جبلي")));
    }
    public static Object toggleMountainCableCarTripConfirm(Object view) {
        return cardAct(view, "بطاقة_رحلة_تلفريك_جبلي",
                "بدل_تأكيد_تلفريك_جبلي", SahlWaveCT::mountainCableCarTripValueOf,
                toggleField("مؤكد"), true);
    }
    public static Object mountainCableCarTripBalanceOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_رحلة_تلفريك_جبلي", "باقي_تلفريك_جبلي_بطاقة"));
        return mountainCableCarTripBalance(s.get("أشخاص"),
                s.get("سعر_شخص"), s.get("عربون"));
    }

    private static Map<String, Object> beachVolleyballCourtValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("مشاركون", (long) (int) num(s.get("مشاركون")));
        out.put("جلسات", (long) (int) num(s.get("جلسات")));
        out.put("إجمالي", beachVolleyballCourtTotal(s.get("مشاركون"),
                s.get("سعر_مشارك"), s.get("جلسات"),
                s.get("سعر_جلسة")));
        out.put("نصيب_مشارك", beachVolleyballParticipantShare(s.get("مشاركون"),
                s.get("سعر_مشارك"), s.get("جلسات"),
                s.get("سعر_جلسة")));
        out.put("جاهز", truthy(s.get("جاهز")));
        return out;
    }
    public static Object beachVolleyballCourtCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_حجز_ملعب_كرة_طائرة_شاطئية",
                "favorite",
                new String[]{"مشاركون", "سعر_مشارك", "جلسات",
                        "سعر_جلسة", "جاهز"},
                new Object[]{4L, 0L, 0L, 0L, false},
                SahlWaveCT::beachVolleyballCourtValueOf,
                (s, v) -> new String[]{
                    text(v.get("مشاركون")) + " مشارك و"
                            + text(v.get("جلسات")) + " جلسة",
                    "الإجمالي " + text(v.get("إجمالي"))
                            + " ج.م — نصيب المشارك "
                            + text(v.get("نصيب_مشارك")) + " ج.م",
                    truthy(v.get("جاهز")) ? "جاهز" : "مش جاهز"},
                null, "بدل جاهزية الصالة",
                toggleField("جاهز"), true);
    }
    public static Object beachVolleyballCourtValue(Object view) {
        return beachVolleyballCourtValueOf(cardState(handle(view,
                "بطاقة_حجز_ملعب_كرة_طائرة_شاطئية", "قيمة_ملعب_كرة_طائرة")));
    }
    public static Object toggleBeachVolleyballHallReady(Object view) {
        return cardAct(view, "بطاقة_حجز_ملعب_كرة_طائرة_شاطئية",
                "بدل_جاهزية_ملعب_كرة_طائرة", SahlWaveCT::beachVolleyballCourtValueOf,
                toggleField("جاهز"), true);
    }
    public static Object beachVolleyballCourtTotalOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_حجز_ملعب_كرة_طائرة_شاطئية", "إجمالي_ملعب_كرة_طائرة_بطاقة"));
        return beachVolleyballCourtTotal(s.get("مشاركون"), s.get("سعر_مشارك"),
                s.get("جلسات"), s.get("سعر_جلسة"));
    }

    private static Map<String, Object> voiceoverRecordingStudioValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("ساعات", (long) (int) num(s.get("ساعات")));
        out.put("ملاعب", (long) (int) num(s.get("ملاعب")));
        out.put("إجمالي", voiceoverRecordingStudioTotal(s.get("ساعات"),
                s.get("سعر_ساعة"), s.get("ملاعب")));
        out.put("نصيب_ملعب", voiceoverRecordingStudioShare(s.get("ساعات"),
                s.get("سعر_ساعة"), s.get("ملاعب")));
        out.put("مؤكد", truthy(s.get("مؤكد")));
        return out;
    }
    public static Object voiceoverRecordingStudioCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_حجز_استوديو_تسجيل_تعليق_صوتي",
                "bolt",
                new String[]{"ساعات", "سعر_ساعة", "ملاعب", "مؤكد"},
                new Object[]{2L, 0L, 1L, false},
                SahlWaveCT::voiceoverRecordingStudioValueOf,
                (s, v) -> new String[]{
                    text(v.get("ملاعب")) + " ملعب لمدة "
                            + text(v.get("ساعات")) + " ساعة",
                    "الإجمالي " + text(v.get("إجمالي"))
                            + " ج.م — نصيب الملعب "
                            + text(v.get("نصيب_ملعب")) + " ج.م",
                    truthy(v.get("مؤكد")) ? "مؤكد" : "مش مؤكد"},
                null, "بدل تأكيد كرة اليد",
                toggleField("مؤكد"), true);
    }
    public static Object voiceoverRecordingStudioValue(Object view) {
        return voiceoverRecordingStudioValueOf(cardState(handle(view,
                "بطاقة_حجز_استوديو_تسجيل_تعليق_صوتي", "قيمة_استوديو_تسجيل_تعليق_صوتي")));
    }
    public static Object toggleVoiceoverRecordingStudioConfirm(Object view) {
        return cardAct(view, "بطاقة_حجز_استوديو_تسجيل_تعليق_صوتي",
                "بدل_تأكيد_استوديو_تعليق_صوتي", SahlWaveCT::voiceoverRecordingStudioValueOf,
                toggleField("مؤكد"), true);
    }
    public static Object voiceoverRecordingStudioTotalOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_حجز_استوديو_تسجيل_تعليق_صوتي", "إجمالي_تعليق_صوتي_بطاقة"));
        return voiceoverRecordingStudioTotal(s.get("ساعات"), s.get("سعر_ساعة"),
                s.get("ملاعب"));
    }
}
