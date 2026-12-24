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
 * موجة CP — أندرويد وتصميم: ميزانية بلاطات فسيفساء حجرية ملونة بحصة
 * وتراكمي وهدف أمثال حكمة سومرية مترجمة ومؤشر هدوء حديقة شاي يابانية
 * وساعات توازن وقفز بهلوان سيرك (Canvas)، منتقيات عرض درج
 * ملاحظات بحثية جانبي واستدارة بطاقة دعوة زفاف ريفي وحشوة صف جدول حصص سباحة أطفال
 * وحجم أيقونة شريط تحرير صور هادئ، حقلا رمز مشغل صيانة مصاعد خشبية شكلي وطول
 * منضدة نجارة ورشة يدوي، وبطاقات ولوحات زجاجية (رقص صوفي/عدة
 * تسلق صخور/استوديو تصوير منتجات/أدراج أدوات رسم مائي/نسيج نوبي/ألوان
 * مائية/خزف راكو/حفظ أسماء أنهار/منطاد هواء ساخن/طوابع بريدية نادرة/
 * بينغ بونغ/عدة غوص حر بحرية/اسكواش زجاجي/مرطبات منزلية).
 * نفس دلالات wave_cp_android.py.
 * حدود: البيانات المعطاة حالة وردود، مش حصص ولا تأجير
 * ولا حجز ولا فحص حقيقي؛ مؤشر الهدوء وساعات التوازن
 * والكتابة أرقام معطاة مش قياس هدوء فعلي ولا تتبع
 * قراءة؛ المنتقيات قيم dp معلنة، ورمز مشغل ترميم الأيقونات
 * ABC123 تنسيق شكلي مش عضوية، وطول منضدة نجارة الورشة يدوي
 * ومرجع 140 سم معلن للمقارنة؛ الزجاج تدرج شفاف بلمعة
 * وحدود، والضبابية الحقيقية في زجاج_سائل API 31+.
 * لم يتم اختبار هذه الموجة على هاتف Galaxy A72 الحقيقي.
 */
public final class SahlWaveCP {
    private SahlWaveCP() {}

    private static final int[] PALETTE = {
        0xFF33566B, 0xFFB07A4F, 0xFF5E7A61,
        0xFF7A6A53, 0xFF3E6B7A, 0xFF6E8B67,
        0xFF9A6A4A, 0xFF546E7A};
    private static final String[][] RESEARCH_NOTES_DRAWER_WIDTHS = {
        {"مدمجة", "280"}, {"متوازنة", "320"}, {"مريحة", "360"}, {"واسعة", "400"}};
    private static final String[][] RUSTIC_WEDDING_INVITATION_RADII = {
        {"هادئة", "12"}, {"متوازنة", "18"}, {"مستديرة", "24"}, {"دائرية", "30"}};
    private static final String[][] KIDS_SWIMMING_SCHEDULE_ROW_PADDINGS = {
        {"مدمجة", "12"}, {"متوازنة", "16"}, {"مريحة", "20"}, {"واسعة", "24"}};
    private static final String[][] PHOTO_EDITOR_TOOLBAR_ICON_SIZES = {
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
            if (kind.equals(m.get("__uiCP"))) return m;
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
        m.put("__uiCP", kind);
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
    public static Object stoneMosaicTileBudgetTotal(Object items) {
        double total = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"مبلغ", "amount", "0"}}))
            total += Math.max(0, num(r.get("مبلغ")));
        return round1(total);
    }
    public static Object stoneMosaicTileBudgetShare(Object count, Object total) {
        if (num(total) <= 0) return 0L;
        return round1(Math.max(0, Math.min(num(total),
                num(count))) / num(total) * 100);
    }
    public static Object stoneMosaicTileBudgetLabel(Object count, Object total) {
        double share = num(stoneMosaicTileBudgetShare(count, total));
        if (share >= 40) return "مهيمن";
        if (share >= 25) return "كبير";
        if (share >= 12) return "متوسط";
        return "صغير";
    }
    public static Object sumerian_wisdomLinesDiff(Object goal, Object done) {
        return round2(num(done) - num(goal));
    }
    public static Object sumerian_wisdomLinesPercent(Object goal,
                                            Object done) {
        if (num(goal) == 0)
            return num(done) > 0 ? 100L : 0L;
        return round1((num(done) - num(goal))
                / Math.abs(num(goal)) * 100);
    }
    public static Object sumerian_wisdomLinesDirection(Object goal,
                                              Object done) {
        if (num(done) > num(goal)) return "فوق الهدف";
        if (num(done) < num(goal)) return "تحت الهدف";
        return "مطابق";
    }
    public static Object japaneseTeaGardenCalmGain(Object first, Object current) {
        return round1(num(current) - num(first));
    }
    public static Object japaneseTeaGardenCalmLevel(Object index) {
        double v = num(index);
        if (v >= 90) return "ممتاز";
        if (v >= 75) return "جيد";
        if (v >= 55) return "متوسط";
        return "ضعيف";
    }
    public static Object japaneseTeaGardenCalmAverage(Object items) {
        List<Map<String, Object>> words = namedRows(items,
                new String[][]{{"مؤشر", "index", "0"}});
        if (words.isEmpty()) return 0L;
        double total = 0;
        for (Map<String, Object> r : words)
            total += Math.max(0, Math.min(100, num(r.get("مؤشر"))));
        return round1(total / words.size());
    }
    public static Object circusAcrobatTrainingDayTotal(Object playing, Object notation) {
        return round1(Math.max(0, num(playing))
                + Math.max(0, num(notation)));
    }
    public static Object acrobatBalanceShare(Object playing,
                                          Object notation) {
        double total = num(circusAcrobatTrainingDayTotal(playing, notation));
        if (total <= 0) return 0L;
        return round1(Math.max(0, num(playing)) / total * 100);
    }
    public static Object circusAcrobatTrainingDayState(Object playing, Object notation) {
        double total = num(circusAcrobatTrainingDayTotal(playing, notation));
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
    public static Object researchNotesDrawerWidthDp(Object name) {
        return tableValue(RESEARCH_NOTES_DRAWER_WIDTHS, name);
    }
    public static Object rusticWeddingInvitationRadiusDp(Object name) {
        return tableValue(RUSTIC_WEDDING_INVITATION_RADII, name);
    }
    public static Object kidsSwimmingScheduleRowPaddingDp(Object name) {
        return tableValue(KIDS_SWIMMING_SCHEDULE_ROW_PADDINGS, name);
    }
    public static Object photoEditorToolbarIconSizeDp(Object name) {
        return tableValue(PHOTO_EDITOR_TOOLBAR_ICON_SIZES, name);
    }
    public static Object normalizeIconRestorationStudioCode(Object value) {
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
    public static Object isValidIconRestorationStudioCode(Object value) {
        return !text(normalizeIconRestorationStudioCode(value)).isEmpty();
    }
    public static Object woodenElevatorServiceCodeNumber(Object value) {
        String code = text(normalizeIconRestorationStudioCode(value));
        return code.isEmpty() ? -1L
                : (long) Integer.parseInt(code.substring(3));
    }
    public static Object workshopCarpentryBenchLengthLabel(Object centimeters) {
        double v = num(centimeters);
        if (v < 80 || v > 200) return "غير محسوبة";
        if (v <= 100) return "ضيق";
        if (v <= 140) return "متوازن";
        if (v <= 170) return "واسع";
        return "واسع جداً";
    }
    public static Object workshopCarpentryBenchLengthLeft(Object centimeters) {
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
    public static Object sufiDanceLessonsSessionsLeft(Object total,
                                          Object attended) {
        return sessionLeft(total, attended);
    }
    public static Object sufiDanceLessonsSessionPrice(Object totalPrice,
                                          Object total) {
        return sessionPrice(totalPrice, total);
    }
    public static Object productPhotoStudioTotal(Object amount,
                                           Object pricePerHour,
                                           Object kits) {
        return round2(Math.max(0, num(amount))
                * Math.max(0, num(pricePerHour))
                * Math.max(0, (int) num(kits)));
    }
    public static Object productPhotoStudioShare(Object amount,
                                           Object pricePerHour,
                                           Object kits) {
        if (num(kits) <= 0) return 0L;
        return round2(num(productPhotoStudioTotal(amount, pricePerHour,
                kits)) / num(kits));
    }
    public static Object nubianWeavingLeft(Object total,
                                         Object attended) {
        return sessionLeft(total, attended);
    }
    public static Object nubianWeavingPrice(Object totalPrice,
                                          Object total) {
        return sessionPrice(totalPrice, total);
    }
    public static Object rakuPotteryWorkshopsLeft(Object total, Object used) {
        return sessionLeft(total, used);
    }
    public static Object rakuPotteryWorkshopPrice(Object totalPrice,
                                        Object total) {
        return sessionPrice(totalPrice, total);
    }
    public static Object hotAirBalloonTripTotal(Object seats,
                                              Object pricePerSeat) {
        return round2(Math.max(0, (int) num(seats))
                * Math.max(0, num(pricePerSeat)));
    }
    public static Object hotAirBalloonTripBalance(Object seats,
                                        Object pricePerSeat,
                                        Object deposit) {
        return round2(Math.max(0,
                num(hotAirBalloonTripTotal(seats, pricePerSeat))
                        - Math.max(0, num(deposit))));
    }
    public static Object tableTennisHallTotal(Object passengers,
                                       Object passengerPrice,
                                       Object meals,
                                       Object mealPrice) {
        return round2(Math.max(0, (int) num(passengers))
                        * Math.max(0, num(passengerPrice))
                + Math.max(0, (int) num(meals))
                        * Math.max(0, num(mealPrice)));
    }
    public static Object morningYogaParticipantShare(Object passengers,
                                            Object passengerPrice,
                                            Object meals,
                                            Object mealPrice) {
        if (num(passengers) <= 0) return 0L;
        return round2(num(tableTennisHallTotal(passengers, passengerPrice,
                meals, mealPrice)) / num(passengers));
    }
    public static Object glassSquashCourtTotal(Object amount,
                                     Object pricePerHour,
                                     Object courts) {
        return round2(Math.max(0, num(amount))
                * Math.max(0, num(pricePerHour))
                * Math.max(0, (int) num(courts)));
    }
    public static Object glassSquashCourtShare(Object amount,
                                     Object pricePerHour,
                                     Object courts) {
        if (num(courts) <= 0) return 0L;
        return round2(num(glassSquashCourtTotal(amount, pricePerHour,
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
    public static Object mountainCampingItemsMissing(Object items) {
        return leftTotals(items, "عدد", "جاهز",
                "count", "ready")[0];
    }
    public static Object rockClimbingKitPercent(Object items) {
        long[] t = leftTotals(items, "عدد", "جاهز",
                "count", "ready");
        return percent(t[1], t[2]);
    }
    public static Object watercolorToolDrawersLeft(Object items) {
        return leftTotals(items, "أدراج", "مرتبة",
                "drawers", "sorted")[0];
    }
    public static Object watercolorToolDrawersPercent(Object items) {
        long[] t = leftTotals(items, "أدراج", "مرتبة",
                "drawers", "sorted");
        return percent(t[1], t[2]);
    }
    public static Object oilPaintTubesMissing(Object items) {
        return leftTotals(items, "عدد", "متوفر",
                "count", "available")[0];
    }
    public static Object oilPaintTubesStockPercent(Object items) {
        long[] t = leftTotals(items, "عدد", "متوفر",
                "count", "available");
        return percent(t[1], t[2]);
    }
    public static Object worldRiverNamesMemorizationWordsLeft(Object items) {
        return leftTotals(items, "أسماء", "حفظت",
                "words", "mastered")[0];
    }
    public static Object worldRiverNamesMemorizationPercent(Object items) {
        long[] t = leftTotals(items, "أسماء", "حفظت",
                "words", "mastered");
        return percent(t[1], t[2]);
    }
    public static Object rarePostageStampsLeft(Object items) {
        return leftTotals(items, "طوابع", "مرتبة",
                "stamps", "sorted")[0];
    }
    public static Object rarePostageStampsPercent(Object items) {
        long[] t = leftTotals(items, "طوابع", "مرتبة",
                "stamps", "sorted");
        return percent(t[1], t[2]);
    }
    public static Object stillLifeDrawingItemsMissing(Object items) {
        return leftTotals(items, "عدد", "جاهز",
                "count", "ready")[0];
    }
    public static Object freedivingKitPercent(Object items) {
        long[] t = leftTotals(items, "عدد", "جاهز",
                "count", "ready");
        return percent(t[1], t[2]);
    }
    public static Object airHumidifierChecksOverdue(Object items) {
        long count = 0;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"أيام_باقية", "days_left", "30"},
                        {"تم", "done", "false"}}))
            if ((int) num(r.get("أيام_باقية")) < 0
                    && !truthy(r.get("تم"))) count++;
        return count;
    }
    public static Object airHumidifierCheckNext(Object items) {
        long best = Long.MAX_VALUE;
        for (Map<String, Object> r : namedRows(items,
                new String[][]{{"أيام_باقية", "days_left", "30"},
                        {"تم", "done", "false"}}))
            if (!truthy(r.get("تم")))
                best = Math.min(best,
                        (int) num(r.get("أيام_باقية")));
        return best == Long.MAX_VALUE ? -1L : best;
    }
    public static Object androidCfComponents() {
        List<Object> out = new ArrayList<>();
        String[] names = {
            "رسم_ميزانية_بلاطات_فسيفساء_حجرية_ملونة",
            "رسم_هدف_أمثال_حكمة_سومرية_مترجمة",
            "رسم_مؤشر_هدوء_حديقة_شاي_يابانية",
            "رسم_ساعات_تدريب_بهلوان_سيرك_هادئ",
            "منتقي_عرض_درج_ملاحظات_بحثية_جانبي",
            "منتقي_استدارة_بطاقة_دعوة_زفاف_ريفي",
            "منتقي_حشوة_صف_جدول_حصص_سباحة_أطفال",
            "منتقي_حجم_أيقونة_شريط_تحرير_صور_هادئ",
            "حقل_رمز_مشغل_صيانة_مصاعد_خشبية",
            "حقل_طول_منضدة_نجارة_ورشة_يدوي",
            "بطاقة_حصص_رقص_صوفي_هادية",
            "لوحة_تجهيز_عدة_تسلق_صخور_جبلية",
            "بطاقة_استئجار_استوديو_تصوير_منتجات",
            "لوحة_تنظيم_أدراج_أدوات_رسم_مائي",
            "بطاقة_ورش_نسيج_نوبي_تقليدي",
            "لوحة_جرد_علب_ألوان_زيتية_فنية",
            "بطاقة_ورش_خزف_راكو_ياباني",
            "لوحة_متابعة_حفظ_أسماء_أنهار_عالمية",
            "بطاقة_رحلة_منطاد_هواء_ساخن",
            "لوحة_ترتيب_طوابع_بريدية_نادرة",
            "بطاقة_حجز_صالة_بينغ_بونغ_هادية",
            "لوحة_تجهيز_عدة_غوص_حر_بحرية",
            "بطاقة_حجز_ملعب_اسكواش_زجاجي",
            "لوحة_فحص_أجهزة_ترطيب_هواء_منزلية"};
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
                "رسم_ميزانية_بلاطات_فسيفساء_حجرية_ملونة", new String[][]{
                {"مبلغ", "amount", "0"}});
        double total = num(stoneMosaicTileBudgetTotal(words));
        if (total <= 0)
            throw new RuntimeException(
                    "ميزانية أدوات الفسيفساء_الحجرية بالصدف لازم إجمالي موجب");
        List<Map<String, Object>> out = new ArrayList<>();
        double cumulative = 0;
        for (Map<String, Object> r : words) {
            double count = num(r.get("مبلغ"));
            if (count < 0)
                throw new RuntimeException(
                        "مبلغ بند أدوات الفسيفساء_الحجرية بالصدف ماينفعش سالباً");
            cumulative += count;
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("مبلغ", norm(count));
            e.put("إجمالي", norm(total));
            e.put("نسبة", stoneMosaicTileBudgetShare(count, total));
            e.put("تراكمي", stoneMosaicTileBudgetShare(cumulative, total));
            e.put("وصف", stoneMosaicTileBudgetLabel(count, total));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validatePersianPoetryPages(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 10,
                "رسم_هدف_أمثال_حكمة_سومرية_مترجمة", new String[][]{
                {"هدف", "goal", "0"},
                {"أنجز", "done", "0"}})) {
            double goal = num(r.get("هدف"));
            double done = num(r.get("أنجز"));
            if (goal < 0 || done < 0)
                throw new RuntimeException(
                        "قيم هدف صفحات الحكمة_السومرية وإنجازها ماينفعش تكون سالبة");
            if (goal == 0 && done == 0)
                throw new RuntimeException(
                        "عنصر صفحات الحكمة_السومرية لازم قيمة موجبة على الأقل");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("هدف", norm(goal));
            e.put("أنجز", norm(done));
            e.put("فرق", sumerian_wisdomLinesDiff(goal, done));
            e.put("نسبة_انحراف", sumerian_wisdomLinesPercent(goal, done));
            e.put("اتجاه", sumerian_wisdomLinesDirection(goal, done));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateEveningAttention(
            Object value) {
        List<Map<String, Object>> words = namedItems(value, 2, 12,
                "رسم_مؤشر_هدوء_حديقة_شاي_يابانية", new String[][]{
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
            e.put("تغير_عن_أول", japaneseTeaGardenCalmGain(first, index));
            e.put("مستوى", japaneseTeaGardenCalmLevel(index));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validatePlaying(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 10,
                "رسم_ساعات_تدريب_بهلوان_سيرك_هادئ", new String[][]{
                {"توازن", "balance", "0"},
                {"قفز", "jump", "0"}})) {
            double playing = num(r.get("توازن"));
            double notation = num(r.get("قفز"));
            if (playing < 0 || notation < 0)
                throw new RuntimeException(
                        "ساعات التوازن والقفز ماينفعش تكون سالبة");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("توازن", norm(playing));
            e.put("قفز", norm(notation));
            e.put("مجموع", circusAcrobatTrainingDayTotal(playing, notation));
            e.put("حصة_بهلوان_سيرك", acrobatBalanceShare(playing, notation));
            e.put("حالة", circusAcrobatTrainingDayState(playing, notation));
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
    private static List<Map<String, Object>> validateMountainCampingBag(
            Object value) {
        return validateProgress(value, "لوحة_تجهيز_عدة_تسلق_صخور_جبلية",
                "عدد", "جاهز", "count", "ready", "5",
                "عدد أغراض الرحلة البحرية لازم موجب والجاهز بين صفر والعدد");
    }
    private static List<Map<String, Object>> validatePictureBooksShelves(
            Object value) {
        return validateProgress(value, "لوحة_تنظيم_أدراج_أدوات_رسم_مائي",
                "أدراج", "مرتبة", "drawers", "sorted", "6",
                "أدراج أدوات مائية المطبخ لازم موجبة والمرتبة بين صفر وعددها");
    }
    private static List<Map<String, Object>> validateWoolYarnBalls(
            Object value) {
        return validateProgress(value, "لوحة_جرد_علب_ألوان_زيتية_فنية",
                "عدد", "متوفر", "count", "available", "10",
                "عدد الألوان المائية لازم موجب والمتوفر بين صفر والعدد");
    }
    private static List<Map<String, Object>> validateStarNamesMemorization(
            Object value) {
        return validateProgress(value, "لوحة_متابعة_حفظ_أسماء_أنهار_عالمية",
                "أسماء", "حفظت", "words", "mastered", "24",
                "أسماء الأسماء_أنهار لازم موجبة والمحفوظة بين صفر وعددها");
    }
    private static List<Map<String, Object>> validateVintageSewingButtons(
            Object value) {
        return validateProgress(value, "لوحة_ترتيب_طوابع_بريدية_نادرة",
                "طوابع", "مرتبة", "stamps", "sorted", "20",
                "طوابع بريدية نادرة لازم موجبة والمرتبة بين صفر وعددها");
    }
    private static List<Map<String, Object>> validateStillLifeDrawingKit(
            Object value) {
        return validateProgress(value, "لوحة_تجهيز_عدة_غوص_حر_بحرية",
                "عدد", "جاهز", "count", "ready", "8",
                "عدد أغراض الرسم الميداني لازم موجب والجاهز بين صفر والعدد");
    }
    private static List<Map<String, Object>> validateCeilingFanCheck(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : namedItems(value, 1, 24,
                "لوحة_فحص_أجهزة_ترطيب_هواء_منزلية", new String[][]{
                {"أيام_باقية", "days_left", "90"},
                {"تم", "done", "false"}})) {
            int days = (int) num(r.get("أيام_باقية"));
            if (days < -365 || days > 730)
                throw new RuntimeException(
                        "أيام فحص أجهزة الترطيب لازم -365..730");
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
    public static Object stoneMosaicTileBudgetCostChart(ViewGroup parent,
                                                Object... args) {
        return chart(parent, args, "رسم_ميزانية_بلاطات_فسيفساء_حجرية_ملونة",
                "schedule", "ميزانية أدوات الفسيفساء_الحجرية بالصدف الشهرية", 260,
                SahlWaveCP::validateOilPaintBudget,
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
    public static Object stoneMosaicTileBudgetValue(Object view) {
        return chartValue(view, "رسم_ميزانية_بلاطات_فسيفساء_حجرية_ملونة",
                "قيمة_ميزانية_بلاطات_فسيفساء_حجرية");
    }
    public static Object updateManuscriptRestorationBudget(Object view,
                                               Object data) {
        return chartUpdate(view, data, "رسم_ميزانية_بلاطات_فسيفساء_حجرية_ملونة",
                "حدث_ميزانية_بلاطات_فسيفساء_حجرية", SahlWaveCP::validateOilPaintBudget);
    }
    public static Object stoneMosaicTileBudgetBiggest(Object view) {
        return chartMetric(view, "رسم_ميزانية_بلاطات_فسيفساء_حجرية_ملونة",
                "أكبر_بند_بلاطات_فسيفساء_حجرية", "نسبة", false);
    }

    public static Object sumerianWisdomGoalChart(ViewGroup parent,
                                            Object... args) {
        return chart(parent, args, "رسم_هدف_أمثال_حكمة_سومرية_مترجمة",
                "arrow_upward", "هدف صفحات ترجمة الحكمة_السومرية", 260,
                SahlWaveCP::validatePersianPoetryPages,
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
    public static Object sumerianWisdomGoalValue(Object view) {
        return chartValue(view, "رسم_هدف_أمثال_حكمة_سومرية_مترجمة",
                "قيمة_هدف_حكمة_سومرية");
    }
    public static Object updatePersianPoetryGoal(Object view, Object data) {
        return chartUpdate(view, data, "رسم_هدف_أمثال_حكمة_سومرية_مترجمة",
                "حدث_هدف_حكمة_سومرية", SahlWaveCP::validatePersianPoetryPages);
    }
    public static Object sumerian_wisdomLinesBest(Object view) {
        return chartMetric(view, "رسم_هدف_أمثال_حكمة_سومرية_مترجمة",
                "أكبر_فرق_حكمة", "فرق", false);
    }

    public static Object japaneseTeaGardenCalmChart(ViewGroup parent,
                                                Object... args) {
        return chart(parent, args, "رسم_مؤشر_هدوء_حديقة_شاي_يابانية",
                "bolt", "مؤشر هدوء حديقة الشاي", 260,
                SahlWaveCP::validateEveningAttention,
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
    public static Object japaneseTeaGardenCalmValue(Object view) {
        return chartValue(view, "رسم_مؤشر_هدوء_حديقة_شاي_يابانية",
                "قيمة_هدوء_حديقة_شاي_يابانية");
    }
    public static Object updateDawnMeditationClarity(Object view, Object data) {
        return chartUpdate(view, data, "رسم_مؤشر_هدوء_حديقة_شاي_يابانية",
                "حدث_هدوء_حديقة_شاي_يابانية", SahlWaveCP::validateEveningAttention);
    }
    public static Object japaneseTeaGardenCalmTop(Object view) {
        return chartMetric(view, "رسم_مؤشر_هدوء_حديقة_شاي_يابانية",
                "أعلى_هدوء_حديقة_شاي_يابانية", "مؤشر", false);
    }

    public static Object circusAcrobatTrainingChart(ViewGroup parent,
                                            Object... args) {
        return chart(parent, args, "رسم_ساعات_تدريب_بهلوان_سيرك_هادئ",
                "favorite", "ساعات التوازن والقفز", 260,
                SahlWaveCP::validatePlaying,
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
                                r.get("توازن")) / max)
                                * (right - left);
                        float notationW = (float) (num(
                                r.get("قفز")) / max)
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
    public static Object circusAcrobatTrainingValue(Object view) {
        return chartValue(view, "رسم_ساعات_تدريب_بهلوان_سيرك_هادئ",
                "قيمة_بهلوان_سيرك_يوم");
    }
    public static Object updateCalligraphyOrnament(Object view, Object data) {
        return chartUpdate(view, data, "رسم_ساعات_تدريب_بهلوان_سيرك_هادئ",
                "حدث_بهلوان_سيرك", SahlWaveCP::validatePlaying);
    }
    public static Object circusAcrobatTrainingPeakDay(Object view) {
        return chartMetric(view, "رسم_ساعات_تدريب_بهلوان_سيرك_هادئ",
                "أعلى_بهلوان_سيرك_يوم", "مجموع", false);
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
    public static Object researchNotesDrawerWidthPicker(ViewGroup parent,
                                               Object... args) {
        return optionPicker(parent, args, "منتقي_عرض_درج_ملاحظات_بحثية_جانبي",
                "tune", RESEARCH_NOTES_DRAWER_WIDTHS);
    }
    public static Object researchNotesDrawerWidthValue(Object view) {
        return optionValue(view, "منتقي_عرض_درج_ملاحظات_بحثية_جانبي",
                "قيمة_عرض_قائمة_ملاحظات_بحثية");
    }
    public static Object setAudioLessonListWidth(Object view,
                                            Object value) {
        return setOption(view, "منتقي_عرض_درج_ملاحظات_بحثية_جانبي",
                "عين_عرض_قائمة_ملاحظات_بحثية", RESEARCH_NOTES_DRAWER_WIDTHS, value);
    }
    public static Object researchNotesDrawerWidthOf(Object view) {
        return researchNotesDrawerWidthDp(researchNotesDrawerWidthValue(view));
    }
    public static Object rusticWeddingInvitationRadiusPicker(ViewGroup parent,
                                            Object... args) {
        return optionPicker(parent, args, "منتقي_استدارة_بطاقة_دعوة_زفاف_ريفي",
                "menu", RUSTIC_WEDDING_INVITATION_RADII);
    }
    public static Object rusticWeddingInvitationRadiusValue(Object view) {
        return optionValue(view, "منتقي_استدارة_بطاقة_دعوة_زفاف_ريفي",
                "قيمة_استدارة_بطاقة_دعوة_زفاف");
    }
    public static Object setRecipeCardRadius(Object view, Object value) {
        return setOption(view, "منتقي_استدارة_بطاقة_دعوة_زفاف_ريفي",
                "عين_استدارة_بطاقة_دعوة_زفاف", RUSTIC_WEDDING_INVITATION_RADII, value);
    }
    public static Object rusticWeddingInvitationRadiusOf(Object view) {
        return rusticWeddingInvitationRadiusDp(rusticWeddingInvitationRadiusValue(view));
    }
    public static Object kidsSwimmingScheduleRowPaddingPicker(ViewGroup parent,
                                           Object... args) {
        return optionPicker(parent, args, "منتقي_حشوة_صف_جدول_حصص_سباحة_أطفال",
                "apps", KIDS_SWIMMING_SCHEDULE_ROW_PADDINGS);
    }
    public static Object kidsSwimmingScheduleRowPaddingValue(Object view) {
        return optionValue(view, "منتقي_حشوة_صف_جدول_حصص_سباحة_أطفال",
                "قيمة_حشوة_صف_جدول_حصص_سباحة_أطفال");
    }
    public static Object setExpenseLogRowPadding(Object view, Object value) {
        return setOption(view, "منتقي_حشوة_صف_جدول_حصص_سباحة_أطفال",
                "عين_حشوة_صف_جدول_حصص_سباحة_أطفال", KIDS_SWIMMING_SCHEDULE_ROW_PADDINGS, value);
    }
    public static Object kidsSwimmingScheduleRowPaddingOf(Object view) {
        return kidsSwimmingScheduleRowPaddingDp(kidsSwimmingScheduleRowPaddingValue(view));
    }
    public static Object photoEditorToolbarIconSizePicker(ViewGroup parent,
                                             Object... args) {
        return optionPicker(parent, args, "منتقي_حجم_أيقونة_شريط_تحرير_صور_هادئ",
                "menu", PHOTO_EDITOR_TOOLBAR_ICON_SIZES);
    }
    public static Object photoEditorToolbarIconSizeValue(Object view) {
        return optionValue(view, "منتقي_حجم_أيقونة_شريط_تحرير_صور_هادئ",
                "قيمة_حجم_أيقونة_شريط_تحرير_صور_هادئ");
    }
    public static Object setDrawingToolbarIconSize(Object view, Object value) {
        return setOption(view, "منتقي_حجم_أيقونة_شريط_تحرير_صور_هادئ",
                "عين_حجم_أيقونة_شريط_تحرير_صور_هادئ", PHOTO_EDITOR_TOOLBAR_ICON_SIZES, value);
    }
    public static Object photoEditorToolbarIconSizeOf(Object view) {
        return photoEditorToolbarIconSizeDp(photoEditorToolbarIconSizeValue(view));
    }

    // ---------------- حقول ----------------
    public static Object woodenElevatorServiceCodeInput(ViewGroup parent,
                                             Object... args) {
        String kind = "حقل_رمز_مشغل_صيانة_مصاعد_خشبية";
        arity(args, 1, 3, kind);
        Object[] cb = new Object[1];
        Object[] rest = splitCb(args, cb);
        String title = text(rest[0]);
        String raw = rest.length > 1 && rest[1] != null
                ? text(rest[1]) : "";
        String value = raw.isEmpty() ? ""
                : text(normalizeIconRestorationStudioCode(raw));
        if (!raw.isEmpty() && value.isEmpty())
            throw new RuntimeException(
                    "رمز مشغل ترميم الأيقونات لازم بصيغة ABC123");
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
                    : text(normalizeIconRestorationStudioCode(typed));
            if (!typed.isEmpty() && normalized.isEmpty()) {
                status.setText("الصيغة لازم ABC123");
                return;
            }
            setValue(m, "value", normalized);
        });
        return box;
    }
    public static Object woodenElevatorServiceCodeValue(Object view) {
        return handle(view, "حقل_رمز_مشغل_صيانة_مصاعد_خشبية",
                "قيمة_رمز_مشغل_صيانة_مصاعد_خشبية").get("value");
    }
    public static Object setIconRestorationStudioCode(Object view, Object value) {
        Map<String, Object> m = handle(view, "حقل_رمز_مشغل_صيانة_مصاعد_خشبية",
                "عين_رمز_مشغل_صيانة_مصاعد_خشبية");
        String raw = text(value);
        String normalized = raw.isEmpty() ? ""
                : text(normalizeIconRestorationStudioCode(raw));
        if (!raw.isEmpty() && normalized.isEmpty())
            throw new RuntimeException(
                    "رمز مشغل ترميم الأيقونات لازم بصيغة ABC123");
        setValue(m, "value", normalized);
        return normalized;
    }
    public static Object woodenElevatorServiceCodeValid(Object view) {
        return isValidIconRestorationStudioCode(woodenElevatorServiceCodeValue(view));
    }
    private static Object parseKidsLibraryShelfLength(Object value) {
        if (value == null || text(value).trim().isEmpty())
            return null;
        String s = arabicDigits(text(value).trim());
        if (!s.matches("\\d+(\\.\\d+)?"))
            throw new RuntimeException(
                    "طول منضدة نجارة الورشة لازم رقماً بين 80 و200");
        double v = num(value);
        if (v < 80 || v > 200)
            throw new RuntimeException(
                    "طول منضدة نجارة الورشة اليدوي لازم 80..200");
        return norm(v);
    }
    private static Map<String, Object> workshopCarpentryBenchLengthDict(Object v) {
        Map<String, Object> out = new LinkedHashMap<>();
        if (v == null) {
            out.put("قيمة", null);
            out.put("وصف", "غير محسوبة");
            out.put("باقي", null);
            out.put("مدخلة", false);
        } else {
            out.put("قيمة", v);
            out.put("وصف", workshopCarpentryBenchLengthLabel(v));
            out.put("باقي", workshopCarpentryBenchLengthLeft(v));
            out.put("مدخلة", true);
        }
        return out;
    }
    public static Object workshopCarpentryBenchLengthInput(ViewGroup parent,
                                              Object... args) {
        String kind = "حقل_طول_منضدة_نجارة_ورشة_يدوي";
        arity(args, 1, 3, kind);
        Object[] cb = new Object[1];
        Object[] rest = splitCb(args, cb);
        String title = text(rest[0]);
        Object value = rest.length > 1
                ? parseKidsLibraryShelfLength(rest[1]) : null;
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
                + text(workshopCarpentryBenchLengthDict(value).get("وصف"))
                + " — عرض يدوي، مش قياس تلقائي", 13f,
                SahlUI.TEXT_DIM, false);
        content.addView(status, SahlUI.lp(content, 2));
        m.put("__redraw", (Runnable) () -> {
            Object v = m.get("value");
            String s = v == null ? "" : text(v);
            if (!input.getText().toString().equals(s))
                input.setText(s);
            status.setText("الوصف: "
                    + text(workshopCarpentryBenchLengthDict(v).get("وصف"))
                    + " — عرض يدوي، مش قياس تلقائي");
        });
        actionButton(content, "تأكيد العرض", true, () -> {
            try {
                Object parsed = parseKidsLibraryShelfLength(
                        input.getText().toString());
                Object old = m.get("value");
                if (old == null ? parsed != null
                        : !old.equals(parsed)) {
                    m.put("value", parsed);
                    redraw(m);
                    fire(m, workshopCarpentryBenchLengthDict(parsed));
                }
            } catch (RuntimeException e) {
                status.setText(e.getMessage());
            }
        });
        return box;
    }
    public static Object workshopCarpentryBenchLengthValue(Object view) {
        return workshopCarpentryBenchLengthDict(handle(view, "حقل_طول_منضدة_نجارة_ورشة_يدوي",
                "قيمة_طول_منضدة_نجارة_ورشة").get("value"));
    }
    public static Object setKidsLibraryShelfLength(Object view, Object value) {
        Map<String, Object> m = handle(view, "حقل_طول_منضدة_نجارة_ورشة_يدوي",
                "عين_طول_منضدة_نجارة_ورشة");
        Object parsed = parseKidsLibraryShelfLength(value);
        Object old = m.get("value");
        if (old == null ? parsed != null : !old.equals(parsed)) {
            m.put("value", parsed);
            redraw(m);
            fire(m, workshopCarpentryBenchLengthDict(parsed));
        }
        return workshopCarpentryBenchLengthDict(parsed);
    }
    public static Object workshopCarpentryBenchLengthLabelOf(Object view) {
        return workshopCarpentryBenchLengthValue(view) instanceof Map
                ? ((Map<?, ?>) workshopCarpentryBenchLengthValue(view)).get("وصف")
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


    public static Object rockClimbingKitBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_تجهيز_عدة_تسلق_صخور_جبلية",
                "apps", "تجهيز عدة تسلق صخور جبلية",
                SahlWaveCP::validateMountainCampingBag,
                items -> "ناقص: " + text(mountainCampingItemsMissing(items)) + " غرض — جاهز " + text(rockClimbingKitPercent(items)) + "%",
                item -> text(item.get("جاهز")) + "/" + text(item.get("عدد")),
                "جهز غرض",
                item -> item.put("جاهز", (long) Math.min(
                        (int) num(item.get("عدد")),
                        (int) num(item.get("جاهز")) + 1)));
    }
    public static Object rockClimbingKitValue(Object view) {
        return boardValue(view, "لوحة_تجهيز_عدة_تسلق_صخور_جبلية", "قيمة_عدة_تسلق_صخور_جبلية");
    }
    public static Object prepareMountainCampingItem(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_تجهيز_عدة_تسلق_صخور_جبلية", "جهز_غرض_تسلق_صخور",
                "جاهز", "عدد", SahlWaveCP::validateMountainCampingBag);
    }
    public static Object rockClimbingKitMissingOf(Object view) {
        return mountainCampingItemsMissing(chartRows(handle(view,
                "لوحة_تجهيز_عدة_تسلق_صخور_جبلية", "ناقص_عدة_تسلق_صخور_جبلية_لوحة")));
    }

    public static Object watercolorToolDrawersBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_تنظيم_أدراج_أدوات_رسم_مائي",
                "home", "تنظيم أدراج أدوات رسم مائي",
                SahlWaveCP::validatePictureBooksShelves,
                items -> "باقي: " + text(watercolorToolDrawersLeft(items)) + " رف — مرتب " + text(watercolorToolDrawersPercent(items)) + "%",
                item -> text(item.get("مرتبة")) + "/" + text(item.get("أدراج")),
                "رتب رف",
                item -> item.put("مرتبة", (long) Math.min(
                        (int) num(item.get("أدراج")),
                        (int) num(item.get("مرتبة")) + 1)));
    }
    public static Object watercolorToolDrawersValue(Object view) {
        return boardValue(view, "لوحة_تنظيم_أدراج_أدوات_رسم_مائي", "قيمة_أدراج_أدوات_مائية");
    }
    public static Object sortPictureBooksShelves(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_تنظيم_أدراج_أدوات_رسم_مائي", "رتب_درج_أدوات_مائية",
                "مرتبة", "أدراج", SahlWaveCP::validatePictureBooksShelves);
    }
    public static Object watercolorToolDrawersLeftOf(Object view) {
        return watercolorToolDrawersLeft(chartRows(handle(view,
                "لوحة_تنظيم_أدراج_أدوات_رسم_مائي", "باقي_أدراج_أدوات_مائية_لوحة")));
    }

    public static Object oilPaintTubesBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_جرد_علب_ألوان_زيتية_فنية",
                "edit", "جرد علب ألوان زيتية فنية",
                SahlWaveCP::validateWoolYarnBalls,
                items -> "ناقص: " + text(oilPaintTubesMissing(items)) + " لون — متوفر " + text(oilPaintTubesStockPercent(items)) + "%",
                item -> text(item.get("متوفر")) + "/" + text(item.get("عدد")),
                "وفر لون",
                item -> item.put("متوفر", (long) Math.min(
                        (int) num(item.get("عدد")),
                        (int) num(item.get("متوفر")) + 1)));
    }
    public static Object oilPaintTubesValue(Object view) {
        return boardValue(view, "لوحة_جرد_علب_ألوان_زيتية_فنية", "قيمة_علب_ألوان_زيتية");
    }
    public static Object stockWoolYarnBalls(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_جرد_علب_ألوان_زيتية_فنية", "وفر_علبة_ألوان_زيتية",
                "متوفر", "عدد", SahlWaveCP::validateWoolYarnBalls);
    }
    public static Object oilPaintTubesMissingOf(Object view) {
        return oilPaintTubesMissing(chartRows(handle(view,
                "لوحة_جرد_علب_ألوان_زيتية_فنية", "ناقص_علب_ألوان_زيتية_لوحة")));
    }

    public static Object worldRiverNamesMemorizationBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_متابعة_حفظ_أسماء_أنهار_عالمية",
                "apps", "متابعة تدريب حفظ أسماء أنهار",
                SahlWaveCP::validateStarNamesMemorization,
                items -> "باقي: " + text(worldRiverNamesMemorizationWordsLeft(items)) + " كلمة — حفظت " + text(worldRiverNamesMemorizationPercent(items)) + "%",
                item -> text(item.get("حفظت")) + "/" + text(item.get("أسماء")),
                "احفظ صف",
                item -> item.put("حفظت", (long) Math.min(
                        (int) num(item.get("أسماء")),
                        (int) num(item.get("حفظت")) + 1)));
    }
    public static Object worldRiverNamesMemorizationValue(Object view) {
        return boardValue(view, "لوحة_متابعة_حفظ_أسماء_أنهار_عالمية", "قيمة_حفظ_أسماء_أنهار");
    }
    public static Object advanceStarNamesMemorizationWord(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_متابعة_حفظ_أسماء_أنهار_عالمية", "تقدم_اسم_نهر",
                "حفظت", "أسماء", SahlWaveCP::validateStarNamesMemorization);
    }
    public static Object worldRiverNamesMemorizationLeftOf(Object view) {
        return worldRiverNamesMemorizationWordsLeft(chartRows(handle(view,
                "لوحة_متابعة_حفظ_أسماء_أنهار_عالمية", "باقي_أسماء_أنهار_لوحة")));
    }

    public static Object rarePostageStampsBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_ترتيب_طوابع_بريدية_نادرة",
                "favorite", "ترتيب طوابع بريدية نادرة",
                SahlWaveCP::validateVintageSewingButtons,
                items -> "باقي: " + text(rarePostageStampsLeft(items)) + " بطاقة — مرتب " + text(rarePostageStampsPercent(items)) + "%",
                item -> text(item.get("مرتبة")) + "/" + text(item.get("طوابع")),
                "رتب بطاقة",
                item -> item.put("مرتبة", (long) Math.min(
                        (int) num(item.get("طوابع")),
                        (int) num(item.get("مرتبة")) + 1)));
    }
    public static Object rarePostageStampsValue(Object view) {
        return boardValue(view, "لوحة_ترتيب_طوابع_بريدية_نادرة", "قيمة_طوابع_بريدية_نادرة");
    }
    public static Object sortVintageSewingButtons(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_ترتيب_طوابع_بريدية_نادرة", "رتب_طابع_بريدي_نادر",
                "مرتبة", "طوابع", SahlWaveCP::validateVintageSewingButtons);
    }
    public static Object rarePostageStampsLeftOf(Object view) {
        return rarePostageStampsLeft(chartRows(handle(view,
                "لوحة_ترتيب_طوابع_بريدية_نادرة", "باقي_طوابع_بريدية_نادرة_لوحة")));
    }

    public static Object freedivingKitBoard(ViewGroup parent,
                                                 Object... args) {
        return board(parent, args, "لوحة_تجهيز_عدة_غوص_حر_بحرية",
                "bolt", "تجهيز عدة غوص حر بحرية ",
                SahlWaveCP::validateStillLifeDrawingKit,
                items -> "ناقص: " + text(stillLifeDrawingItemsMissing(items)) + " غرض — جاهز " + text(freedivingKitPercent(items)) + "%",
                item -> text(item.get("جاهز")) + "/" + text(item.get("عدد")),
                "جهز غرض",
                item -> item.put("جاهز", (long) Math.min(
                        (int) num(item.get("عدد")),
                        (int) num(item.get("جاهز")) + 1)));
    }
    public static Object freedivingKitValue(Object view) {
        return boardValue(view, "لوحة_تجهيز_عدة_غوص_حر_بحرية", "قيمة_عدة_غوص_حر_بحرية");
    }
    public static Object prepareStillLifeDrawingItem(Object view,
                                           Object itemName,
                                           Object... rest) {
        return boardAdd(view, itemName, rest,
                "لوحة_تجهيز_عدة_غوص_حر_بحرية", "جهز_غرض_غوص_حر",
                "جاهز", "عدد", SahlWaveCP::validateStillLifeDrawingKit);
    }
    public static Object freedivingKitMissingOf(Object view) {
        return stillLifeDrawingItemsMissing(chartRows(handle(view,
                "لوحة_تجهيز_عدة_غوص_حر_بحرية", "ناقص_عدة_غوص_حر_بحرية_لوحة")));
    }

    public static Object airHumidifierCheckBoard(ViewGroup parent,
                                            Object... args) {
        return board(parent, args, "لوحة_فحص_أجهزة_ترطيب_هواء_منزلية",
                "build", "فحص أجهزة ترطيب هواء منزلية",
                SahlWaveCP::validateCeilingFanCheck,
                items -> "متأخرة: "
                        + text(airHumidifierChecksOverdue(items))
                        + " — الأقرب بعد "
                        + text(airHumidifierCheckNext(items)) + " يوم",
                item -> truthy(item.get("تم")) ? "تم"
                        : "باقي " + text(item.get("أيام_باقية"))
                                + " يوم",
                "بدل حالة",
                item -> item.put("تم", !truthy(item.get("تم"))));
    }
    public static Object airHumidifierCheckValue(Object view) {
        return boardValue(view, "لوحة_فحص_أجهزة_ترطيب_هواء_منزلية",
                "قيمة_لوحة_مرطبات_سقف");
    }
    public static Object toggleCeilingFanCheckDone(Object view,
                                             Object itemName) {
        return boardToggle(view, itemName,
                "لوحة_فحص_أجهزة_ترطيب_هواء_منزلية", "بدل_تم_فحص_مرطب",
                SahlWaveCP::validateCeilingFanCheck);
    }
    public static Object airHumidifierCheckOverdueOf(Object view) {
        return airHumidifierChecksOverdue(chartRows(handle(view,
                "لوحة_فحص_أجهزة_ترطيب_هواء_منزلية",
                "متأخرات_فحص_مرطبات_لوحة")));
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
            case "بطاقة_حصص_رقص_صوفي_هادية":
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
            case "بطاقة_استئجار_استوديو_تصوير_منتجات":
                if (num(s.get("ساعات")) < 1
                        || num(s.get("ساعات")) > 12)
                    throw new RuntimeException(
                            "ساعات استئجار قاعة الإلقاء المسرحي لازم 1..12");
                if (num(s.get("سعر_ساعة")) < 0
                        || num(s.get("قاعات")) <= 0)
                    throw new RuntimeException(
                            "سعر عرض الاستوديو تصوير منتجات وعدد القاعات لازم موجبين");
                break;
            case "بطاقة_ورش_نسيج_نوبي_تقليدي":
                if (num(s.get("حصص")) <= 0)
                    throw new RuntimeException(
                            "ورش النسيج النوبي لازم تكون موجبة");
                if (num(s.get("حضر")) < 0
                        || num(s.get("حضر"))
                                > num(s.get("حصص")))
                    throw new RuntimeException(
                            "ورش النسيج النوبي المحضورة لازم بين صفر والكل");
                if (num(s.get("سعر")) < 0)
                    throw new RuntimeException(
                            "سعر ورش النسيج النوبي ماينفعش سالباً");
                break;
            case "بطاقة_ورش_خزف_راكو_ياباني":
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
            case "بطاقة_رحلة_منطاد_هواء_ساخن":
                if (num(s.get("أشخاص")) < 1
                        || num(s.get("أشخاص")) > 30)
                    throw new RuntimeException(
                            "أشخاص رحلة المركب الشراعي لازم 1..30");
                if (num(s.get("سعر_شخص")) < 0)
                    throw new RuntimeException(
                            "سعر شخص رحلة المركب الشراعي ماينفعش سالباً");
                if (num(s.get("عربون")) < 0
                        || num(s.get("عربون")) > num(
                                hotAirBalloonTripTotal(
                                        s.get("أشخاص"),
                                        s.get("سعر_شخص"))))
                    throw new RuntimeException(
                            "عربون رحلة المركب الشراعي لازم بين صفر والإجمالي");
                break;
            case "بطاقة_حجز_صالة_بينغ_بونغ_هادية":
                if (num(s.get("مشاركون")) < 1
                        || num(s.get("مشاركون")) > 40)
                    throw new RuntimeException(
                            "مشاركو صالة البينغ بونغ لازم 1..40");
                if (num(s.get("سعر_مشارك")) < 0
                        || num(s.get("جلسات")) < 0
                        || num(s.get("سعر_جلسة")) < 0)
                    throw new RuntimeException(
                            "أسعار صالة البينغ بونغ وجلساتها ماينفعش سالبة");
                break;
            case "بطاقة_حجز_ملعب_اسكواش_زجاجي":
                if (num(s.get("ساعات")) < 1
                        || num(s.get("ساعات")) > 8)
                    throw new RuntimeException(
                            "ساعات حجز ملعب كرة اليد الشاطئية لازم 1..8");
                if (num(s.get("سعر_ساعة")) < 0
                        || num(s.get("ملاعب")) <= 0)
                    throw new RuntimeException(
                            "سعر ساعة كرة اليد وعدد الملاعب لازم موجبين");
                break;
            default:
                break;
        }
    }

    private static Map<String, Object> sufiDanceLessonsValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("حصص", (long) (int) num(s.get("حصص")));
        out.put("حضر", (long) (int) num(s.get("حضر")));
        out.put("باقية", sufiDanceLessonsSessionsLeft(s.get("حصص"),
                s.get("حضر")));
        out.put("سعر_حصة", sufiDanceLessonsSessionPrice(s.get("سعر"),
                s.get("حصص")));
        out.put("نسبة", percent(num(s.get("حضر")),
                num(s.get("حصص"))));
        return out;
    }
    public static Object sufiDanceLessonsCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_حصص_رقص_صوفي_هادية",
                "edit",
                new String[]{"حصص", "حضر", "سعر"},
                new Object[]{10L, 0L, 0L},
                SahlWaveCP::sufiDanceLessonsValueOf,
                (s, v) -> new String[]{
                    "حضر " + text(v.get("حضر")) + " من "
                            + text(v.get("حصص")) + " لقاء",
                    "باقي " + text(v.get("باقية"))
                            + " درس — سعر الدرس "
                            + text(v.get("سعر_حصة")) + " ج.م"},
                "نسبة", "احضر حصة رقص صوفي",
                incrementField("حضر", "حصص"), false);
    }
    public static Object sufiDanceLessonsValue(Object view) {
        return sufiDanceLessonsValueOf(cardState(handle(view,
                "بطاقة_حصص_رقص_صوفي_هادية", "قيمة_حصص_رقص_صوفي_هادية")));
    }
    public static Object attendQanunLessons(Object view) {
        return cardAct(view, "بطاقة_حصص_رقص_صوفي_هادية",
                "احضر_حصة_رقص_صوفي", SahlWaveCP::sufiDanceLessonsValueOf,
                incrementField("حضر", "حصص"), false);
    }
    public static Object sufiDanceLessonsLeftOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_حصص_رقص_صوفي_هادية", "باقي_رقص_صوفي_هادئ_بطاقة"));
        return sufiDanceLessonsSessionsLeft(s.get("حصص"), s.get("حضر"));
    }

    private static Map<String, Object> productPhotoStudioValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("ساعات", (long) (int) num(s.get("ساعات")));
        out.put("قاعات", (long) (int) num(s.get("قاعات")));
        out.put("إجمالي", productPhotoStudioTotal(s.get("ساعات"),
                s.get("سعر_ساعة"), s.get("قاعات")));
        out.put("نصيب_استوديو", productPhotoStudioShare(s.get("ساعات"),
                s.get("سعر_ساعة"), s.get("قاعات")));
        out.put("جاهز", truthy(s.get("جاهز")));
        return out;
    }
    public static Object productPhotoStudioCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_استئجار_استوديو_تصوير_منتجات",
                "bolt",
                new String[]{"ساعات", "سعر_ساعة", "قاعات", "جاهز"},
                new Object[]{2L, 0L, 1L, false},
                SahlWaveCP::productPhotoStudioValueOf,
                (s, v) -> new String[]{
                    text(v.get("قاعات")) + " استوديو تصوير منتجات لمدة "
                            + text(v.get("ساعات")) + " قراءةة",
                    "الإجمالي " + text(v.get("إجمالي"))
                            + " ج.م — نصيب الاستوديو تصوير منتجات "
                            + text(v.get("نصيب_استوديو")) + " ج.م",
                    truthy(v.get("جاهز")) ? "جاهز" : "مش جاهز"},
                null, "بدل جاهزية الاستوديو تصوير منتجات",
                toggleField("جاهز"), true);
    }
    public static Object productPhotoStudioValue(Object view) {
        return productPhotoStudioValueOf(cardState(handle(view,
                "بطاقة_استئجار_استوديو_تصوير_منتجات", "قيمة_استوديو_تصوير_منتجات")));
    }
    public static Object toggleTheatreElocutionHallReady(Object view) {
        return cardAct(view, "بطاقة_استئجار_استوديو_تصوير_منتجات",
                "بدل_جاهزية_استوديو_تصوير", SahlWaveCP::productPhotoStudioValueOf,
                toggleField("جاهز"), true);
    }
    public static Object productPhotoStudioTotalOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_استئجار_استوديو_تصوير_منتجات", "إجمالي_استوديو_تصوير_بطاقة"));
        return productPhotoStudioTotal(s.get("ساعات"), s.get("سعر_ساعة"),
                s.get("قاعات"));
    }

    private static Map<String, Object> nubianWeavingValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("حصص", (long) (int) num(s.get("حصص")));
        out.put("حضر", (long) (int) num(s.get("حضر")));
        out.put("باقية", nubianWeavingLeft(s.get("حصص"),
                s.get("حضر")));
        out.put("سعر_الدرس", nubianWeavingPrice(s.get("سعر"),
                s.get("حصص")));
        out.put("نسبة", percent(num(s.get("حضر")),
                num(s.get("حصص"))));
        return out;
    }
    public static Object nubianWeavingCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_ورش_نسيج_نوبي_تقليدي",
                "apps",
                new String[]{"حصص", "حضر", "سعر"},
                new Object[]{24L, 0L, 0L},
                SahlWaveCP::nubianWeavingValueOf,
                (s, v) -> new String[]{
                    "حضر " + text(v.get("حضر")) + " من "
                            + text(v.get("حصص")) + " حصة",
                    "باقي " + text(v.get("باقية"))
                            + " حصة — سعر الحصة "
                            + text(v.get("سعر_الدرس")) + " ج.م"},
                "نسبة", "احضر درس نسيج نوبي",
                incrementField("حضر", "حصص"), false);
    }
    public static Object nubianWeavingValue(Object view) {
        return nubianWeavingValueOf(cardState(handle(view,
                "بطاقة_ورش_نسيج_نوبي_تقليدي", "قيمة_ورش_نسيج_نوبي")));
    }
    public static Object attendPalestinianEmbroideryLesson(Object view) {
        return cardAct(view, "بطاقة_ورش_نسيج_نوبي_تقليدي",
                "احضر_ورشة_نسيج_نوبي", SahlWaveCP::nubianWeavingValueOf,
                incrementField("حضر", "حصص"), false);
    }
    public static Object nubianWeavingLeftOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_ورش_نسيج_نوبي_تقليدي",
                "باقي_ورش_نسيج_نوبي_بطاقة"));
        return nubianWeavingLeft(s.get("حصص"), s.get("حضر"));
    }

    private static Map<String, Object> rakuPotteryValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("حصص", (long) (int) num(s.get("حصص")));
        out.put("حضر", (long) (int) num(s.get("حضر")));
        out.put("باقية", rakuPotteryWorkshopsLeft(s.get("حصص"),
                s.get("حضر")));
        out.put("سعر_ورشة_خزف_راكو", rakuPotteryWorkshopPrice(s.get("سعر"),
                s.get("حصص")));
        out.put("نسبة", percent(num(s.get("حضر")),
                num(s.get("حصص"))));
        return out;
    }
    public static Object rakuPotteryWorkshopCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_ورش_خزف_راكو_ياباني",
                "apps",
                new String[]{"حصص", "حضر", "سعر"},
                new Object[]{20L, 0L, 0L},
                SahlWaveCP::rakuPotteryValueOf,
                (s, v) -> new String[]{
                    "لعب " + text(v.get("حضر")) + " من "
                            + text(v.get("حصص")) + " مباراة",
                    "باقي " + text(v.get("باقية"))
                            + " حصة — سعر الحصة "
                            + text(v.get("سعر_ورشة_خزف_راكو")) + " ج.م"},
                "نسبة", "احضر ورشة خزف راكو",
                incrementField("حضر", "حصص"), false);
    }
    public static Object rakuPotteryValue(Object view) {
        return rakuPotteryValueOf(cardState(handle(view,
                "بطاقة_ورش_خزف_راكو_ياباني", "قيمة_ورش_خزف_راكو_ياباني")));
    }
    public static Object attendScentedCandleWorkshop(Object view) {
        return cardAct(view, "بطاقة_ورش_خزف_راكو_ياباني",
                "احضر_ورشة_خزف_راكو", SahlWaveCP::rakuPotteryValueOf,
                incrementField("حضر", "حصص"), false);
    }
    public static Object rakuPotteryLeftOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_ورش_خزف_راكو_ياباني",
                "باقي_ورش_خزف_راكو_ياباني_بطاقة"));
        return rakuPotteryWorkshopsLeft(s.get("حصص"), s.get("حضر"));
    }

    private static Map<String, Object> hotAirBalloonTripValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("أشخاص", (long) (int) num(s.get("أشخاص")));
        out.put("إجمالي", hotAirBalloonTripTotal(s.get("أشخاص"),
                s.get("سعر_شخص")));
        out.put("عربون", norm(num(s.get("عربون"))));
        out.put("باقي", hotAirBalloonTripBalance(s.get("أشخاص"),
                s.get("سعر_شخص"), s.get("عربون")));
        out.put("نسبة_عربون", percent(num(s.get("عربون")),
                num(hotAirBalloonTripTotal(s.get("أشخاص"),
                        s.get("سعر_شخص")))));
        out.put("مؤكد", truthy(s.get("مؤكد")));
        return out;
    }
    public static Object hotAirBalloonTripCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_رحلة_منطاد_هواء_ساخن",
                "home",
                new String[]{"أشخاص", "سعر_شخص", "عربون", "مؤكد"},
                new Object[]{4L, 0L, 0L, false},
                SahlWaveCP::hotAirBalloonTripValueOf,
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
    public static Object hotAirBalloonTripValue(Object view) {
        return hotAirBalloonTripValueOf(cardState(handle(view,
                "بطاقة_رحلة_منطاد_هواء_ساخن", "قيمة_منطاد_هواء")));
    }
    public static Object toggleRiverRowingTripConfirm(Object view) {
        return cardAct(view, "بطاقة_رحلة_منطاد_هواء_ساخن",
                "بدل_تأكيد_منطاد_هواء", SahlWaveCP::hotAirBalloonTripValueOf,
                toggleField("مؤكد"), true);
    }
    public static Object hotAirBalloonTripBalanceOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_رحلة_منطاد_هواء_ساخن", "باقي_منطاد_هواء_بطاقة"));
        return hotAirBalloonTripBalance(s.get("أشخاص"),
                s.get("سعر_شخص"), s.get("عربون"));
    }

    private static Map<String, Object> tableTennisHallValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("مشاركون", (long) (int) num(s.get("مشاركون")));
        out.put("جلسات", (long) (int) num(s.get("جلسات")));
        out.put("إجمالي", tableTennisHallTotal(s.get("مشاركون"),
                s.get("سعر_مشارك"), s.get("جلسات"),
                s.get("سعر_جلسة")));
        out.put("نصيب_مشارك", morningYogaParticipantShare(s.get("مشاركون"),
                s.get("سعر_مشارك"), s.get("جلسات"),
                s.get("سعر_جلسة")));
        out.put("جاهز", truthy(s.get("جاهز")));
        return out;
    }
    public static Object tableTennisHallCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_حجز_صالة_بينغ_بونغ_هادية",
                "favorite",
                new String[]{"مشاركون", "سعر_مشارك", "جلسات",
                        "سعر_جلسة", "جاهز"},
                new Object[]{4L, 0L, 0L, 0L, false},
                SahlWaveCP::tableTennisHallValueOf,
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
    public static Object tableTennisHallValue(Object view) {
        return tableTennisHallValueOf(cardState(handle(view,
                "بطاقة_حجز_صالة_بينغ_بونغ_هادية", "قيمة_صالة_بينغ_بونغ")));
    }
    public static Object toggleMorningYogaHallReady(Object view) {
        return cardAct(view, "بطاقة_حجز_صالة_بينغ_بونغ_هادية",
                "بدل_جاهزية_صالة_بينغ_بونغ", SahlWaveCP::tableTennisHallValueOf,
                toggleField("جاهز"), true);
    }
    public static Object tableTennisHallTotalOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_حجز_صالة_بينغ_بونغ_هادية", "إجمالي_صالة_بينغ_بونغ_بطاقة"));
        return tableTennisHallTotal(s.get("مشاركون"), s.get("سعر_مشارك"),
                s.get("جلسات"), s.get("سعر_جلسة"));
    }

    private static Map<String, Object> glassSquashCourtValueOf(
            Map<String, Object> s) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", s.get("عنوان"));
        out.put("ساعات", (long) (int) num(s.get("ساعات")));
        out.put("ملاعب", (long) (int) num(s.get("ملاعب")));
        out.put("إجمالي", glassSquashCourtTotal(s.get("ساعات"),
                s.get("سعر_ساعة"), s.get("ملاعب")));
        out.put("نصيب_ملعب", glassSquashCourtShare(s.get("ساعات"),
                s.get("سعر_ساعة"), s.get("ملاعب")));
        out.put("مؤكد", truthy(s.get("مؤكد")));
        return out;
    }
    public static Object glassSquashCourtCard(ViewGroup parent,
                                              Object... args) {
        return card(parent, args, "بطاقة_حجز_ملعب_اسكواش_زجاجي",
                "bolt",
                new String[]{"ساعات", "سعر_ساعة", "ملاعب", "مؤكد"},
                new Object[]{2L, 0L, 1L, false},
                SahlWaveCP::glassSquashCourtValueOf,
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
    public static Object glassSquashCourtValue(Object view) {
        return glassSquashCourtValueOf(cardState(handle(view,
                "بطاقة_حجز_ملعب_اسكواش_زجاجي", "قيمة_ملعب_اسكواش_زجاجي")));
    }
    public static Object toggleBeachHandballCourtConfirm(Object view) {
        return cardAct(view, "بطاقة_حجز_ملعب_اسكواش_زجاجي",
                "بدل_تأكيد_اسكواش_زجاجي", SahlWaveCP::glassSquashCourtValueOf,
                toggleField("مؤكد"), true);
    }
    public static Object glassSquashCourtTotalOf(Object view) {
        Map<String, Object> s = cardState(handle(view,
                "بطاقة_حجز_ملعب_اسكواش_زجاجي", "إجمالي_اسكواش_زجاجي_بطاقة"));
        return glassSquashCourtTotal(s.get("ساعات"), s.get("سعر_ساعة"),
                s.get("ملاعب"));
    }
}
