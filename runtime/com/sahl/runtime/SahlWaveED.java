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
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * موجة ED — أندرويد وتصميم: 24 مكوناً جديداً (رسوم Canvas ومنتقيات
 * وحقول وبطاقات ولوحات زجاجية) بمواضيع ساعات برج قروية وبحيرات
 * أفريقيا وخلجان صخرية ورقص نوبي ومتحف ألعاب خشبية ومهرجان تمر
 * واحات وخرائط بحرية ومنارة حجرية وحارس منارة وعصا دفع قارب قنوات
 * ونحت أبنوسي واقتران كواكب وعرائس ورقية وطوابع بريدية وفخار
 * فيومي وأعشاب جبلية وسجاد حريري وبراكين جزر وطائرة شراعية
 * وأصداف بحرية وكروكيه ومذنبات خافتة ودوبلاج رسوم وحبال رافعات.
 * نفس دلالات wave_ed_android.py.
 * حدود: البيانات المعطاة حالة وردود، مش حجز ولا تأجير ولا فحص
 * حقيقي؛ مؤشر الوضوح وساعات التدريب أرقام معطاة مش قياس فعلي
 * ولا تتبع تدريب؛ المنتقيات قيم dp معلنة، ورمز حارس المنارة
 * AB1234 تنسيق شكلي مش عضوية، وطول عصا دفع القارب يدوي ومرجع
 * 250 سم معلن للمقارنة؛ الزجاج تدرج شفاف بلمعة وحدود،
 * والضبابية الحقيقية في زجاج_سائل API 31+.
 * لم يتم اختبار هذه الموجة على هاتف Galaxy A72 الحقيقي.
 */
public final class SahlWaveED {
    private SahlWaveED() {}

    private static final int[] PALETTE = {
        0xFF2F5D5A, 0xFFB07A4F, 0xFF5E7A61,
        0xFF7A6A53, 0xFF3E6B7A, 0xFF6E8B67,
        0xFF9A6A4A, 0xFF546E7A};
    private static final String[][] FIELDS_NUBIAN_DANCE = {{"تدريب_رقص", "dance_drill", "0"}, {"تدريب_إيقاع", "rhythm_drill", "0"}};
    private static final String[][] TABLE_WOODEN_TOYS_MUSEUM = {{"مدمجة", "300"}, {"متوازنة", "340"}, {"مريحة", "380"}, {"طويلة", "420"}};
    private static final String[][] TABLE_OASIS_DATES_FESTIVAL = {{"هادئة", "10"}, {"متوازنة", "16"}, {"مستديرة", "22"}, {"دائرية", "28"}};
    private static final String[][] TABLE_NAUTICAL_MAPS_LIBRARY = {{"مدمجة", "10"}, {"متوازنة", "14"}, {"مريحة", "18"}, {"طويلة", "22"}};
    private static final String[][] TABLE_STONE_LIGHTHOUSE_PANEL = {{"صغير", "18"}, {"متوازن", "22"}, {"كبير", "26"}, {"ضخم", "30"}};
    private static final String[][] FIELDS_PLANETS_CONJUNCTION = {{"عدد", "count", "5"}, {"جاهز", "ready", "0"}};
    private static final String[][] FIELDS_STAMPS_DRAWERS = {{"أدراج", "drawers", "6"}, {"مرتبة", "sorted", "0"}};
    private static final String[][] FIELDS_MOUNTAIN_HERBS = {{"صناديق", "boxes", "12"}, {"متوفر", "available", "0"}};
    private static final String[][] FIELDS_ISLAND_VOLCANOES = {{"أسماء", "names", "28"}, {"حفظت", "mastered", "0"}};
    private static final String[][] FIELDS_SEA_SHELLS = {{"عينات", "samples", "24"}, {"مرتبة", "sorted", "0"}};
    private static final String[][] FIELDS_FAINT_COMETS = {{"عدد", "count", "8"}, {"جاهز", "ready", "0"}};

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
    private static boolean truthy(Object v) {
        return v instanceof Boolean ? (Boolean) v
                : v != null && num(v) != 0;
    }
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
    private static List<Map<String, Object>> named(
            Object value, int lo, int hi, String label,
            String[][] fields) {
        List<Object> list = listOf(value);
        if (list == null || list.size() < lo || list.size() > hi)
            throw new RuntimeException(
                    label + " بياخد من " + lo + " لـ" + hi + " عنصراً");
        List<Map<String, Object>> out = new ArrayList<>();
        List<String> names = new ArrayList<>();
        for (Object item : list) {
            Map<String, Object> map = mapOf(item);
            List<Object> tuple = listOf(item);
            String name;
            if (map != null) {
                Object n = getAny(map, "اسم", "name");
                if (n == null) n = getAny(map, "عنوان", "title");
                name = text(n);
            } else if (tuple != null && !tuple.isEmpty()) {
                name = text(tuple.get(0));
            } else {
                name = text(item);
            }
            if (name.isEmpty() || names.contains(name))
                throw new RuntimeException(
                        "عنصر " + label + " من غير اسم أو اسمه مكرر");
            names.add(name);
            Map<String, Object> entry = new LinkedHashMap<>();
            entry.put("اسم", name);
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
                entry.put(f[0], v == null ? def : v);
            }
            out.add(entry);
        }
        return out;
    }

    // ---------------- دوال نقية (مفسر = Java بالحرف) ----------------
    private static Object pShareTotal(Object items, String ar, String en) {
        double total = 0;
        for (Map<String, Object> r
                : namedRows(items, new String[][]{{ar, en, "0"}}))
            total += Math.max(0, num(r.get(ar)));
        return round1(total);
    }
    private static Object pShare(Object count, Object total) {
        if (num(total) <= 0) return 0L;
        return round1(Math.max(0, Math.min(num(total), num(count)))
                / num(total) * 100);
    }
    private static Object pShareLabel(Object count, Object total) {
        double share = num(pShare(count, total));
        if (share >= 40) return "مهيمن";
        if (share >= 25) return "كبير";
        if (share >= 12) return "متوسط";
        return "صغير";
    }
    private static Object pDiff(Object goal, Object done) {
        return round2(num(done) - num(goal));
    }
    private static Object pGoalPercent(Object goal, Object done) {
        if (num(goal) == 0) return num(done) > 0 ? 100L : 0L;
        return round1((num(done) - num(goal))
                / Math.abs(num(goal)) * 100);
    }
    private static Object pDirection(Object goal, Object done) {
        if (num(done) > num(goal)) return "فوق الهدف";
        if (num(done) < num(goal)) return "تحت الهدف";
        return "مطابق";
    }
    private static Object pGain(Object first, Object current) {
        return round1(num(current) - num(first));
    }
    private static Object pLevel(Object index) {
        double v = num(index);
        if (v >= 90) return "ممتاز";
        if (v >= 75) return "جيد";
        if (v >= 55) return "متوسط";
        return "ضعيف";
    }
    private static Object pAverage(Object items, String ar, String en) {
        List<Map<String, Object>> words =
                namedRows(items, new String[][]{{ar, en, "0"}});
        if (words.isEmpty()) return 0L;
        double sum = 0;
        for (Map<String, Object> r : words)
            sum += Math.max(0, Math.min(100, num(r.get(ar))));
        return round1(sum / words.size());
    }
    private static Object pTotal2(Object a, Object b) {
        return round1(Math.max(0, num(a)) + Math.max(0, num(b)));
    }
    private static Object pShare2(Object a, Object b) {
        double total = num(pTotal2(a, b));
        if (total <= 0) return 0L;
        return round1(Math.max(0, num(a)) / total * 100);
    }
    private static Object pState2(Object a, Object b,
                                  double t1, double t2, double t3) {
        double total = num(pTotal2(a, b));
        if (total >= t1) return "طويل";
        if (total >= t2) return "متوازن";
        if (total >= t3) return "قصير";
        return "قصير جداً";
    }
    private static Object tableValue(String[][] table, Object name) {
        String wanted = text(name).trim();
        for (String[] row : table)
            if (row[0].equals(wanted))
                return (long) Integer.parseInt(row[1]);
        return -1L;
    }
    private static Object pNormalize(Object value) {
        String s = arabicDigits(text(value).trim()).toUpperCase()
                .replaceAll("[\\s_-]+", "");
        java.util.regex.Matcher m =
                java.util.regex.Pattern.compile("([A-Z]{2})(\\d{4})")
                        .matcher(s);
        String letter;
        int number;
        if (m.matches()) {
            letter = m.group(1);
            number = Integer.parseInt(m.group(2));
        } else {
            java.util.regex.Matcher m2 =
                    java.util.regex.Pattern.compile("(\\d{4})([A-Z]{2})")
                            .matcher(s);
            if (!m2.matches()) return "";
            letter = m2.group(2);
            number = Integer.parseInt(m2.group(1));
        }
        if (number < 1000 || number > 9999) return "";
        return letter + number;
    }
    private static Object pValid(Object value) {
        return !text(pNormalize(value)).isEmpty();
    }
    private static Object pCodeNumber(Object value) {
        String code = text(pNormalize(value));
        return code.isEmpty() ? -1L
                : (long) Integer.parseInt(code.substring(2));
    }
    private static Object pLengthLabel(Object cm, double lo, double hi,
                                       double b1, double b2, double b3) {
        double v = num(cm);
        if (v < lo || v > hi) return "غير محسوبة";
        if (v <= b1) return "قصير";
        if (v <= b2) return "متوازن";
        if (v <= b3) return "طويل";
        return "طويل جداً";
    }
    private static Object pLengthLeft(Object cm, double ref) {
        return round1(ref - num(cm));
    }
    private static Object pLeft(Object total, Object done) {
        return (long) Math.max(0, (int) num(total) - (int) num(done));
    }
    private static Object pPrice(Object totalPrice, Object total) {
        if (num(total) <= 0) return 0L;
        return round2(Math.max(0, num(totalPrice)) / num(total));
    }
    private static Object[] leftPercent(Object items, String[][] fields) {
        List<Map<String, Object>> words = namedRows(items, fields);
        long total = 0, done = 0;
        for (Map<String, Object> r : words) {
            long t = Math.max(0, (int) num(r.get(fields[0][0])));
            total += t;
            done += Math.max(0, Math.min(t,
                    (int) num(r.get(fields[1][0]))));
        }
        return new Object[]{total - done, percent(done, total)};
    }
    private static Object pMissing(Object items, String[][] fields) {
        return leftPercent(items, fields)[0];
    }
    private static Object pBoardPercent(Object items,
                                        String[][] fields) {
        return leftPercent(items, fields)[1];
    }
    private static Object pTotal3(Object amount, Object price,
                                  Object units) {
        return round2(Math.max(0, num(amount))
                * Math.max(0, num(price))
                * Math.max(0, (int) num(units)));
    }
    private static Object pShare3(Object amount, Object price,
                                  Object units) {
        if (num(units) <= 0) return 0L;
        return round2(num(pTotal3(amount, price, units)) / num(units));
    }
    private static Object pTripTotal(Object people, Object price) {
        return round2(Math.max(0, (int) num(people))
                * Math.max(0, num(price)));
    }
    private static Object pTripBalance(Object people, Object price,
                                       Object deposit) {
        return round2(Math.max(0, num(pTripTotal(people, price))
                - Math.max(0, num(deposit))));
    }
    private static Object pTotal4(Object people, Object price,
                                  Object rounds, Object roundPrice) {
        return round2(Math.max(0, (int) num(people))
                * Math.max(0, num(price))
                + Math.max(0, (int) num(rounds))
                * Math.max(0, num(roundPrice)));
    }
    private static Object pShare4(Object people, Object price,
                                  Object rounds, Object roundPrice) {
        if (num(people) <= 0) return 0L;
        return round2(num(pTotal4(people, price, rounds, roundPrice))
                / num(people));
    }
    private static final String[][] DUE_FIELDS = {
        {"أيام_باقية", "days_left", "30"}, {"تم", "done", "false"}};
    private static Object pOverdue(Object items) {
        long n = 0;
        for (Map<String, Object> r : namedRows(items, DUE_FIELDS))
            if ((int) num(r.get("أيام_باقية")) < 0
                    && !truthy(r.get("تم"))) n++;
        return n;
    }
    private static Object pNextDue(Object items) {
        Integer best = null;
        for (Map<String, Object> r : namedRows(items, DUE_FIELDS)) {
            if (truthy(r.get("تم"))) continue;
            int d = (int) num(r.get("أيام_باقية"));
            if (best == null || d < best) best = d;
        }
        return best == null ? -1L : (long) best;
    }

    // ---------------- تحقق ----------------
    private interface Validator {
        List<Map<String, Object>> apply(Object value);
    }
    private static List<Map<String, Object>> validateShare(
            Object value, String label, String title,
            String ar, String en) {
        List<Map<String, Object>> words = named(value, 2, 12, label,
                new String[][]{{ar, en, "0"}});
        double total = num(pShareTotal(words, ar, en));
        if (total <= 0) throw new RuntimeException(
                title + " لازم إجمالي موجب");
        List<Map<String, Object>> out = new ArrayList<>();
        double cumulative = 0;
        for (Map<String, Object> r : words) {
            double count = num(r.get(ar));
            if (count < 0) throw new RuntimeException(
                    "مبلغ البند ماينفعش سالباً");
            cumulative += count;
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put(ar, norm(count));
            e.put("إجمالي", norm(total));
            e.put("نسبة", pShare(count, total));
            e.put("تراكمي", pShare(cumulative, total));
            e.put("وصف", pShareLabel(count, total));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateGoal(
            Object value, String label) {
        List<Map<String, Object>> words = named(value, 1, 10, label,
                new String[][]{{"هدف", "goal", "0"},
                               {"أنجز", "done", "0"}});
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : words) {
            double goal = num(r.get("هدف")), done = num(r.get("أنجز"));
            if (goal < 0 || done < 0) throw new RuntimeException(
                    "قيم الهدف وإنجازه ماينفعش تكون سالبة");
            if (goal == 0 && done == 0) throw new RuntimeException(
                    "عنصر الهدف لازم قيمة موجبة على الأقل");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put("هدف", norm(goal));
            e.put("أنجز", norm(done));
            e.put("فرق", pDiff(goal, done));
            e.put("نسبة_انحراف", pGoalPercent(goal, done));
            e.put("اتجاه", pDirection(goal, done));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateIndex(
            Object value, String label, String ar, String en) {
        List<Map<String, Object>> words = named(value, 2, 12, label,
                new String[][]{{ar, en, "0"}});
        double first = num(words.get(0).get(ar));
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : words) {
            double index = num(r.get(ar));
            if (index < 0 || index > 100) throw new RuntimeException(
                    "المؤشر المعطى لازم 0..100");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put(ar, norm(index));
            e.put("تغير_عن_أول", pGain(first, index));
            e.put("مستوى", pLevel(index));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateStack(
            Object value, String label, String[][] fields,
            String shareKey, double t1, double t2, double t3) {
        List<Map<String, Object>> words =
                named(value, 1, 10, label, fields);
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : words) {
            double a = num(r.get(fields[0][0]));
            double b = num(r.get(fields[1][0]));
            if (a < 0 || b < 0) throw new RuntimeException(
                    "ساعات التدريب ماينفعش تكون سالبة");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put(fields[0][0], norm(a));
            e.put(fields[1][0], norm(b));
            e.put("مجموع", pTotal2(a, b));
            e.put(shareKey, pShare2(a, b));
            e.put("حالة", pState2(a, b, t1, t2, t3));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateBoard(
            Object value, String label, String title,
            String[][] fields) {
        List<Map<String, Object>> words =
                named(value, 1, 30, label, fields);
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : words) {
            int total = (int) num(r.get(fields[0][0]));
            int done = (int) num(r.get(fields[1][0]));
            if (total <= 0 || done < 0 || done > total)
                throw new RuntimeException(fields[0][0] + " " + title
                        + " لازم موجب والمنجز بين صفر والكل");
            Map<String, Object> e = new LinkedHashMap<>();
            e.put("اسم", r.get("اسم"));
            e.put(fields[0][0], (long) total);
            e.put(fields[1][0], (long) done);
            e.put("باقي", (long) (total - done));
            e.put("نسبة", percent(done, total));
            out.add(e);
        }
        return out;
    }
    private static List<Map<String, Object>> validateDue(
            Object value, String label) {
        List<Map<String, Object>> words = named(value, 1, 24, label,
                new String[][]{{"أيام_باقية", "days_left", "90"},
                               {"تم", "done", "false"}});
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : words) {
            int days = (int) num(r.get("أيام_باقية"));
            if (days < -365 || days > 730) throw new RuntimeException(
                    "أيام الفحص لازم -365..730");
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

    // ---------------- واجهة ----------------
    private static final class ChartView extends View {
        List<Map<String, Object>> words;
        String mode, k1, k2;
        ChartView(Context c) { super(c); }
        @Override protected void onDraw(Canvas canvas) {
            super.onDraw(canvas);
            if (words == null || words.isEmpty()) return;
            Context c = getContext();
            Paint bar = new Paint(Paint.ANTI_ALIAS_FLAG);
            Paint txt = new Paint(Paint.ANTI_ALIAS_FLAG);
            txt.setColor(SahlUI.TEXT);
            txt.setTextSize(dp(c, 12));
            txt.setTypeface(SahlUI.font(false));
            float w = getWidth(), h = getHeight();
            float labelW = dp(c, 74), left = labelW + dp(c, 8);
            float right = w - dp(c, 58);
            if ("index".equals(mode)) {
                bar.setStrokeWidth(dp(c, 3));
                float stepX = words.size() > 1
                        ? (w - dp(c, 32)) / (words.size() - 1) : 0;
                float prevX = 0, prevY = 0;
                for (int i = 0; i < words.size(); i++) {
                    double v = num(words.get(i).get(k1));
                    float x = dp(c, 16) + stepX * i;
                    float y = (float) (h - dp(c, 24)
                            - (h - dp(c, 48)) * v / 100.0);
                    bar.setColor(PALETTE[i % PALETTE.length]);
                    if (i > 0) canvas.drawLine(prevX, prevY, x, y, bar);
                    canvas.drawCircle(x, y, dp(c, 5), bar);
                    canvas.drawText(text(words.get(i).get(k1)),
                            x - dp(c, 8), y - dp(c, 10), txt);
                    prevX = x; prevY = y;
                }
                return;
            }
            double max = 0.001;
            for (Map<String, Object> r : words) {
                if ("share".equals(mode))
                    max = Math.max(max, num(r.get("نسبة")));
                else if ("goal".equals(mode))
                    max = Math.max(max, Math.max(num(r.get("هدف")),
                            num(r.get("أنجز"))));
                else
                    max = Math.max(max, num(r.get("مجموع")));
            }
            float rowH = (h - dp(c, 16)) / words.size();
            for (int i = 0; i < words.size(); i++) {
                Map<String, Object> r = words.get(i);
                float y = dp(c, 8) + rowH * i;
                canvas.drawText(text(r.get("اسم")), dp(c, 4),
                        y + rowH * 0.62f, txt);
                if ("share".equals(mode)) {
                    bar.setColor(PALETTE[i % PALETTE.length]);
                    float bw = (float) ((right - left)
                            * num(r.get("نسبة")) / max);
                    canvas.drawRoundRect(new RectF(left, y + dp(c, 3),
                            left + Math.max(dp(c, 4), bw),
                            y + rowH - dp(c, 3)), dp(c, 6), dp(c, 6), bar);
                    canvas.drawText(text(r.get("نسبة")) + "٪",
                            right + dp(c, 6), y + rowH * 0.62f, txt);
                } else if ("goal".equals(mode)) {
                    bar.setColor(0xFFB9C4C0);
                    float gw = (float) ((right - left)
                            * num(r.get("هدف")) / max);
                    canvas.drawRoundRect(new RectF(left, y + dp(c, 2),
                            left + Math.max(dp(c, 3), gw),
                            y + rowH * 0.48f), dp(c, 5), dp(c, 5), bar);
                    bar.setColor(PALETTE[i % PALETTE.length]);
                    float dw = (float) ((right - left)
                            * num(r.get("أنجز")) / max);
                    canvas.drawRoundRect(new RectF(left,
                            y + rowH * 0.52f,
                            left + Math.max(dp(c, 3), dw),
                            y + rowH - dp(c, 2)), dp(c, 5), dp(c, 5), bar);
                    canvas.drawText(text(r.get("فرق")),
                            right + dp(c, 6), y + rowH * 0.62f, txt);
                } else {
                    float bw = (float) ((right - left)
                            * num(r.get(k1)) / max);
                    bar.setColor(PALETTE[i % PALETTE.length]);
                    canvas.drawRoundRect(new RectF(left, y + dp(c, 3),
                            left + bw, y + rowH - dp(c, 3)),
                            dp(c, 6), dp(c, 6), bar);
                    float bw2 = (float) ((right - left)
                            * num(r.get(k2)) / max);
                    bar.setColor(PALETTE[(i + 3) % PALETTE.length]);
                    canvas.drawRoundRect(new RectF(left + bw,
                            y + dp(c, 3), left + bw + bw2,
                            y + rowH - dp(c, 3)), dp(c, 6), dp(c, 6), bar);
                    canvas.drawText(text(r.get("مجموع")),
                            right + dp(c, 6), y + rowH * 0.62f, txt);
                }
            }
        }
    }
    private static Object chart(ViewGroup parent, Object[] args,
                                String kind, String title, String icon,
                                String mode, String k1, String k2,
                                Validator validator) {
        arity(args, 1, 2, kind);
        Object[] cb = new Object[1];
        Object[] rest = splitCb(args, cb);
        if (rest.length == 0) throw new RuntimeException(
                kind + " محتاجة بيانات");
        List<Map<String, Object>> words = validator.apply(rest[0]);
        LinearLayout box = card(parent, false, kind, icon, title);
        Map<String, Object> m = state(box);
        m.put("value", words);
        m.put("__cb", cb[0]);
        ChartView view = new ChartView(parent.getContext());
        view.mode = mode; view.k1 = k1; view.k2 = k2;
        view.words = words;
        view.setContentDescription(title);
        content(m).addView(view, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                dp(parent.getContext(), 240)));
        m.put("__redraw", (Runnable) () -> {
            @SuppressWarnings("unchecked")
            List<Map<String, Object>> v =
                    (List<Map<String, Object>>) m.get("value");
            view.words = v;
            view.invalidate();
        });
        return box;
    }
    @SuppressWarnings("unchecked")
    private static List<Map<String, Object>> listValue(
            Map<String, Object> m) {
        return (List<Map<String, Object>>) m.get("value");
    }
    private static Object chartValue(Object view, String kind,
                                     String name) {
        return copyMaps(listValue(handle(view, kind, name)));
    }
    private static Object chartUpdate(Object view, Object value,
                                      String kind, String name,
                                      Validator validator) {
        Map<String, Object> m = handle(view, kind, name);
        List<Map<String, Object>> words = validator.apply(value);
        m.put("value", words);
        redraw(m);
        fire(m, copyMaps(words));
        return copyMaps(words);
    }
    private static Object chartMetric(Object view, String kind,
                                      String name, String key,
                                      boolean abs) {
        List<Map<String, Object>> words =
                listValue(handle(view, kind, name));
        Map<String, Object> best = words.get(0);
        for (Map<String, Object> r : words) {
            double v = abs ? Math.abs(num(r.get(key)))
                    : num(r.get(key));
            double b = abs ? Math.abs(num(best.get(key)))
                    : num(best.get(key));
            if (v > b) best = r;
        }
        return copyMaps(Arrays.asList(best)).get(0);
    }
    private static Object picker(ViewGroup parent, Object[] args,
                                 String kind, String icon,
                                 String[][] table) {
        arity(args, 1, 3, kind);
        Object[] cb = new Object[1];
        Object[] rest = splitCb(args, cb);
        String title = rest.length > 0 ? text(rest[0]) : kind;
        String chosen = rest.length > 1 && rest[1] != null
                && !text(rest[1]).isEmpty()
                ? text(rest[1]) : table[1][0];
        if (num(tableValue(table, chosen)) < 0)
            throw new RuntimeException(
                    kind + " اختيار مش معروف «" + chosen + "»");
        LinearLayout box = card(parent, false, kind, icon, title);
        Map<String, Object> m = state(box);
        m.put("title", title);
        m.put("value", chosen);
        m.put("__cb", cb[0]);
        Runnable build = () -> {
            LinearLayout c = content(m);
            c.removeAllViews();
            LinearLayout r = null;
            for (int i = 0; i < table.length; i++) {
                if (i % 2 == 0) {
                    r = row(parent.getContext());
                    c.addView(r, SahlUI.lp(c, 4));
                }
                String label = table[i][0];
                TextView b = pill(parent.getContext(), label,
                        label.equals(m.get("value")));
                b.setOnClickListener(v -> setValue(m, "value", label));
                LinearLayout.LayoutParams lp = weight();
                lp.setMarginEnd(dp(parent.getContext(), 8));
                r.addView(b, lp);
            }
            infoLine(c, text(m.get("value")) + " — "
                    + text(tableValue(table, m.get("value"))) + "dp");
        };
        m.put("__redraw", build);
        build.run();
        return box;
    }
    private static Object pickerValue(Object view, String kind,
                                      String name) {
        return handle(view, kind, name).get("value");
    }
    private static Object setPicker(Object view, Object value,
                                    String kind, String name,
                                    String[][] table) {
        Map<String, Object> m = handle(view, kind, name);
        List<String> labels = new ArrayList<>();
        for (String[] row : table) labels.add(row[0]);
        String chosen = value instanceof Number
                ? labels.get(indexOf(labels, value, kind))
                : text(value);
        if (!labels.contains(chosen)) throw new RuntimeException(
                kind + " اختيار مش معروف «" + chosen + "»");
        setValue(m, "value", chosen);
        return chosen;
    }
    private static EditText editField(Context c, String hint,
                                      String value, boolean numeric) {
        EditText e = new EditText(c);
        e.setHint(hint);
        e.setText(value);
        e.setTextSize(15f * SahlUI.FONT_SCALE);
        e.setTextColor(SahlUI.TEXT);
        e.setTypeface(SahlUI.font(false));
        e.setBackground(bg(c, SahlUI.SURFACE_HIGH, SahlUI.RADIUS));
        e.setPadding(dp(c, 14), dp(c, 10), dp(c, 14), dp(c, 10));
        e.setMinHeight(dp(c, 52));
        e.setImeOptions(EditorInfo.IME_ACTION_DONE);
        if (numeric) e.setInputType(InputType.TYPE_CLASS_NUMBER
                | InputType.TYPE_NUMBER_FLAG_DECIMAL);
        return e;
    }
    private static Object codeInput(ViewGroup parent, Object[] args,
                                    String kind, String icon,
                                    String titleHint) {
        arity(args, 1, 3, kind);
        Object[] cb = new Object[1];
        Object[] rest = splitCb(args, cb);
        String title = text(rest[0]);
        String raw = rest.length > 1 && rest[1] != null
                ? text(rest[1]) : "";
        String value = raw.isEmpty() ? "" : text(pNormalize(raw));
        if (!raw.isEmpty() && value.isEmpty())
            throw new RuntimeException(
                    "رمز " + titleHint + " لازم بصيغة AB1234");
        LinearLayout box = card(parent, false, kind, icon, title);
        Map<String, Object> m = state(box);
        m.put("title", title);
        m.put("value", value);
        m.put("__cb", cb[0]);
        EditText e = editField(parent.getContext(), "AB1234", value,
                false);
        content(m).addView(e, SahlUI.lp(content(m), 4));
        TextView note = label(parent.getContext(),
                value.isEmpty() ? "تنسيق شكلي AB1234" : value,
                13.5f, SahlUI.TEXT_DIM, false);
        content(m).addView(note, SahlUI.lp(content(m), 2));
        actionButton(content(m), "تأكيد الرمز", true, () -> {
            String v = text(e.getText()).trim();
            String n = v.isEmpty() ? "" : text(pNormalize(v));
            if (!v.isEmpty() && n.isEmpty()) {
                note.setText("رمز مش صالح — الصيغة AB1234");
                return;
            }
            e.setText(n);
            note.setText(n.isEmpty() ? "تنسيق شكلي AB1234" : n);
            setValue(m, "value", n);
        });
        m.put("__redraw", (Runnable) () -> {
            e.setText(text(m.get("value")));
            note.setText(text(m.get("value")).isEmpty()
                    ? "تنسيق شكلي AB1234" : text(m.get("value")));
        });
        return box;
    }
    private static Object codeValue(Object view, String kind,
                                    String name) {
        return handle(view, kind, name).get("value");
    }
    private static Object setCode(Object view, Object value,
                                  String kind, String name,
                                  String titleHint) {
        Map<String, Object> m = handle(view, kind, name);
        String raw = text(value);
        String v = raw.isEmpty() ? "" : text(pNormalize(raw));
        if (!raw.isEmpty() && v.isEmpty()) throw new RuntimeException(
                "رمز " + titleHint + " لازم بصيغة AB1234");
        setValue(m, "value", v);
        return v;
    }
    private static Map<String, Object> lengthDict(
            Object v, double lo, double hi, double ref,
            double b1, double b2, double b3) {
        Map<String, Object> d = new LinkedHashMap<>();
        if (v == null) {
            d.put("قيمة", null);
            d.put("وصف", "غير محسوبة");
            d.put("باقي", null);
            d.put("مدخلة", false);
        } else {
            d.put("قيمة", v);
            d.put("وصف", pLengthLabel(v, lo, hi, b1, b2, b3));
            d.put("باقي", pLengthLeft(v, ref));
            d.put("مدخلة", true);
        }
        return d;
    }
    private static Object parseLength(Object value, String title,
                                      double lo, double hi) {
        if (value == null || text(value).trim().isEmpty()) return null;
        if (value instanceof String && !arabicDigits(
                text(value).trim()).matches("\\d+(\\.\\d+)?"))
            throw new RuntimeException("طول " + title
                    + " لازم رقماً بين " + (long) lo + " و" + (long) hi);
        double v = num(value);
        if (v < lo || v > hi) throw new RuntimeException(
                "طول " + title + " اليدوي لازم "
                + (long) lo + ".." + (long) hi);
        return norm(v);
    }
    private static Object lengthInput(ViewGroup parent, Object[] args,
                                      String kind, String icon,
                                      String titleHint, double lo,
                                      double hi, double ref, double b1,
                                      double b2, double b3) {
        arity(args, 1, 3, kind);
        Object[] cb = new Object[1];
        Object[] rest = splitCb(args, cb);
        String title = text(rest[0]);
        Object v = rest.length > 1
                ? parseLength(rest[1], titleHint, lo, hi) : null;
        LinearLayout box = card(parent, false, kind, icon, title);
        Map<String, Object> m = state(box);
        m.put("title", title);
        m.put("value", v);
        m.put("__cb", cb[0]);
        EditText e = editField(parent.getContext(),
                "الطول بالسنتيمتر", v == null ? "" : text(v), true);
        content(m).addView(e, SahlUI.lp(content(m), 4));
        TextView note = label(parent.getContext(),
                text(lengthDict(v, lo, hi, ref, b1, b2, b3)
                        .get("وصف")),
                13.5f, SahlUI.TEXT_DIM, false);
        content(m).addView(note, SahlUI.lp(content(m), 2));
        actionButton(content(m), "تأكيد الطول", true, () -> {
            try {
                Object nv = parseLength(text(e.getText()), titleHint,
                        lo, hi);
                boolean changed = m.get("value") == null
                        ? nv != null : !m.get("value").equals(nv);
                m.put("value", nv);
                note.setText(text(lengthDict(nv, lo, hi, ref, b1, b2,
                        b3).get("وصف")));
                if (changed) fire(m,
                        lengthDict(nv, lo, hi, ref, b1, b2, b3));
            } catch (RuntimeException ex) {
                note.setText(ex.getMessage());
            }
        });
        m.put("__redraw", (Runnable) () -> {
            e.setText(m.get("value") == null
                    ? "" : text(m.get("value")));
            note.setText(text(lengthDict(m.get("value"), lo, hi, ref,
                    b1, b2, b3).get("وصف")));
        });
        return box;
    }
    private static Object lengthValue(Object view, String kind,
                                      String name, double lo, double hi,
                                      double ref, double b1, double b2,
                                      double b3) {
        Map<String, Object> m = handle(view, kind, name);
        return lengthDict(m.get("value"), lo, hi, ref, b1, b2, b3);
    }
    private static Object setLength(Object view, Object value,
                                    String kind, String name,
                                    String titleHint, double lo,
                                    double hi, double ref, double b1,
                                    double b2, double b3) {
        Map<String, Object> m = handle(view, kind, name);
        Object v = parseLength(value, titleHint, lo, hi);
        boolean changed = m.get("value") == null
                ? v != null : !m.get("value").equals(v);
        m.put("value", v);
        redraw(m);
        Map<String, Object> d =
                lengthDict(v, lo, hi, ref, b1, b2, b3);
        if (changed) fire(m, d);
        return d;
    }
    private static Object board(ViewGroup parent, Object[] args,
                                String kind, String title, String icon,
                                String[][] fields, Validator validator,
                                String actionLabel) {
        arity(args, 1, 2, kind);
        Object[] cb = new Object[1];
        Object[] rest = splitCb(args, cb);
        if (rest.length == 0) throw new RuntimeException(
                kind + " محتاجة عناصر");
        List<Map<String, Object>> words = validator.apply(rest[0]);
        LinearLayout box = card(parent, true, kind, icon, title);
        Map<String, Object> m = state(box);
        m.put("value", words);
        m.put("__cb", cb[0]);
        Runnable build = () -> {
            LinearLayout c = content(m);
            c.removeAllViews();
            List<Map<String, Object>> items = listValue(m);
            for (int i = 0; i < items.size(); i++) {
                Map<String, Object> r = items.get(i);
                LinearLayout line = row(parent.getContext());
                TextView t = label(parent.getContext(),
                        text(r.get("اسم")) + " — "
                        + text(r.get(fields[1][0])) + "/"
                        + text(r.get(fields[0][0])),
                        14f, SahlUI.TEXT, false);
                line.addView(t, weight());
                TextView b = pill(parent.getContext(), actionLabel,
                        false);
                final int idx = i;
                b.setOnClickListener(v -> boardAdvanceState(m, idx, 1,
                        fields, validator));
                line.addView(b);
                c.addView(line, SahlUI.lp(c, 4));
                double total = num(r.get(fields[0][0]));
                progress(c, total > 0
                        ? num(r.get(fields[1][0])) / total : 0,
                        PALETTE[i % PALETTE.length]);
            }
            infoLine(c, "الناقص: "
                    + text(pMissing(items, fields)));
        };
        m.put("__redraw", build);
        build.run();
        return box;
    }
    private static Object boardAdvanceState(Map<String, Object> m,
                                            int idx, int amount,
                                            String[][] fields,
                                            Validator validator) {
        List<Map<String, Object>> items = listValue(m);
        Map<String, Object> item = items.get(idx);
        int total = (int) num(item.get(fields[0][0]));
        int done = (int) num(item.get(fields[1][0]));
        item.put(fields[1][0],
                (long) Math.min(total, done + amount));
        m.put("value", validator.apply(items));
        redraw(m);
        fire(m, copyMaps(listValue(m)));
        return copyMaps(listValue(m));
    }
    private static Object boardAdvance(Object view, Object item,
                                       Object[] amountArgs,
                                       String kind, String name,
                                       String[][] fields,
                                       Validator validator) {
        Map<String, Object> m = handle(view, kind, name);
        int idx = indexOf(titlesOf(listValue(m)), item, name);
        int amount = amountArgs.length > 0
                ? (int) num(amountArgs[0]) : 1;
        if (amount <= 0) throw new RuntimeException(
                name + " الكمية لازم موجبة");
        return boardAdvanceState(m, idx, amount, fields, validator);
    }
    private static Object dueBoard(ViewGroup parent, Object[] args,
                                   String kind, String title,
                                   String icon, Validator validator) {
        arity(args, 1, 2, kind);
        Object[] cb = new Object[1];
        Object[] rest = splitCb(args, cb);
        if (rest.length == 0) throw new RuntimeException(
                kind + " محتاجة عناصر");
        List<Map<String, Object>> words = validator.apply(rest[0]);
        LinearLayout box = card(parent, true, kind, icon, title);
        Map<String, Object> m = state(box);
        m.put("value", words);
        m.put("__cb", cb[0]);
        Runnable build = () -> {
            LinearLayout c = content(m);
            c.removeAllViews();
            List<Map<String, Object>> items = listValue(m);
            for (int i = 0; i < items.size(); i++) {
                Map<String, Object> r = items.get(i);
                LinearLayout line = row(parent.getContext());
                String status = truthy(r.get("تم")) ? "تم"
                        : truthy(r.get("متأخر")) ? "متأخر"
                        : "باقي " + text(r.get("أيام_باقية")) + " يوم";
                TextView t = label(parent.getContext(),
                        text(r.get("اسم")) + " — " + status,
                        14f, SahlUI.TEXT, false);
                line.addView(t, weight());
                TextView b = pill(parent.getContext(),
                        truthy(r.get("تم")) ? "رجوع" : "تم", false);
                final int idx = i;
                b.setOnClickListener(v -> dueToggleState(m, idx,
                        validator));
                line.addView(b);
                c.addView(line, SahlUI.lp(c, 4));
            }
            infoLine(c, "المتأخرات: " + text(pOverdue(items)));
        };
        m.put("__redraw", build);
        build.run();
        return box;
    }
    private static Object dueToggleState(Map<String, Object> m,
                                         int idx,
                                         Validator validator) {
        List<Map<String, Object>> items = listValue(m);
        Map<String, Object> item = items.get(idx);
        item.put("تم", !truthy(item.get("تم")));
        m.put("value", validator.apply(items));
        redraw(m);
        fire(m, copyMaps(listValue(m)));
        return copyMaps(listValue(m));
    }
    private static Object dueToggle(Object view, Object item,
                                    String kind, String name,
                                    Validator validator) {
        Map<String, Object> m = handle(view, kind, name);
        int idx = indexOf(titlesOf(listValue(m)), item, name);
        return dueToggleState(m, idx, validator);
    }
    // بطاقات: حالة في m["state"]، القيمة/الإجراء/المقياس حسب النوع
    private interface CardValue {
        Map<String, Object> of(Map<String, Object> s);
    }
    private static Object cardCreate(ViewGroup parent, Object[] args,
                                     String kind, String icon,
                                     String[] fields, Object[] defaults,
                                     CardValue valueFn,
                                     String actionLabel,
                                     java.util.function.Consumer<
                                             Map<String, Object>> act,
                                     boolean fireBool, String boolField,
                                     java.util.function.Consumer<
                                             Map<String, Object>> validate) {
        arity(args, 1, fields.length + 3, kind);
        Object[] cb = new Object[1];
        Object[] rest = splitCb(args, cb);
        if (rest.length == 0) throw new RuntimeException(
                kind + " محتاجة عنواناً");
        String title = text(rest[0]);
        List<Object> vals = new ArrayList<>(
                Arrays.asList(rest).subList(1, rest.length));
        String image = "";
        if (vals.size() > fields.length
                && vals.get(vals.size() - 1) instanceof String)
            image = text(vals.remove(vals.size() - 1));
        Map<String, Object> s = new LinkedHashMap<>();
        s.put("عنوان", title);
        s.put("صورة", image);
        for (int i = 0; i < fields.length; i++)
            s.put(fields[i], i < vals.size() ? vals.get(i)
                    : defaults[i]);
        validate.accept(s);
        LinearLayout box = card(parent, true, kind, icon, title);
        Map<String, Object> m = state(box);
        m.put("state", s);
        m.put("__cb", cb[0]);
        Runnable build = () -> {
            LinearLayout c = content(m);
            c.removeAllViews();
            if (!text(s.get("صورة")).isEmpty())
                assetImage(c, text(s.get("صورة")));
            Map<String, Object> v = valueFn.of(s);
            for (Map.Entry<String, Object> e : v.entrySet()) {
                if (e.getKey().equals("عنوان")) continue;
                infoLine(c, e.getKey() + ": " + text(e.getValue()));
            }
            actionButton(c, actionLabel, true, () -> {
                act.accept(s);
                redraw(m);
                fire(m, fireBool ? s.get(boolField) : valueFn.of(s));
            });
        };
        m.put("__redraw", build);
        build.run();
        return box;
    }
    @SuppressWarnings("unchecked")
    private static Map<String, Object> cardState(
            Object view, String kind, String name) {
        return (Map<String, Object>)
                handle(view, kind, name).get("state");
    }
    private static Object cardAct(Object view, String kind, String name,
                                  CardValue valueFn,
                                  java.util.function.Consumer<
                                          Map<String, Object>> act,
                                  boolean fireBool, String boolField) {
        Map<String, Object> m = handle(view, kind, name);
        @SuppressWarnings("unchecked")
        Map<String, Object> s =
                (Map<String, Object>) m.get("state");
        act.accept(s);
        redraw(m);
        Object result = fireBool ? s.get(boolField) : valueFn.of(s);
        fire(m, result);
        return result;
    }
    private static Object cardValueOf(Object view, String kind,
                                      String name, CardValue fn) {
        return fn.of(cardState(view, kind, name));
    }
    private static void need(boolean cond, String msg) {
        if (!cond) throw new RuntimeException(msg);
    }

    private static Map<String, Object> sessionValue(
            Map<String, Object> s) {
        Map<String, Object> v = new LinkedHashMap<>();
        v.put("عنوان", s.get("عنوان"));
        v.put("حصص", (long) (int) num(s.get("حصص")));
        v.put("حضر", (long) (int) num(s.get("حضر")));
        v.put("باقية", pLeft(s.get("حصص"), s.get("حضر")));
        v.put("سعر_حصة", pPrice(s.get("سعر"), s.get("حصص")));
        v.put("نسبة", percent(num(s.get("حضر")), num(s.get("حصص"))));
        return v;
    }
    private static Map<String, Object> rentValue(
            Map<String, Object> s, String unit, String toggle) {
        Map<String, Object> v = new LinkedHashMap<>();
        v.put("عنوان", s.get("عنوان"));
        v.put("ساعات", (long) (int) num(s.get("ساعات")));
        v.put(unit, (long) (int) num(s.get(unit)));
        v.put("إجمالي", pTotal3(s.get("ساعات"), s.get("سعر_ساعة"),
                s.get(unit)));
        v.put("نصيب", pShare3(s.get("ساعات"), s.get("سعر_ساعة"),
                s.get(unit)));
        v.put(toggle, truthy(s.get(toggle)));
        return v;
    }
    private static Map<String, Object> tripValue(
            Map<String, Object> s) {
        Map<String, Object> v = new LinkedHashMap<>();
        Object total = pTripTotal(s.get("أشخاص"), s.get("سعر_شخص"));
        v.put("عنوان", s.get("عنوان"));
        v.put("أشخاص", (long) (int) num(s.get("أشخاص")));
        v.put("إجمالي", total);
        v.put("عربون", norm(num(s.get("عربون"))));
        v.put("باقي", pTripBalance(s.get("أشخاص"),
                s.get("سعر_شخص"), s.get("عربون")));
        v.put("نسبة_عربون", percent(num(s.get("عربون")), num(total)));
        v.put("مؤكد", truthy(s.get("مؤكد")));
        return v;
    }
    private static Map<String, Object> compositeValue(
            Map<String, Object> s) {
        Map<String, Object> v = new LinkedHashMap<>();
        v.put("عنوان", s.get("عنوان"));
        v.put("مشاركون", (long) (int) num(s.get("مشاركون")));
        v.put("جولات", (long) (int) num(s.get("جولات")));
        v.put("إجمالي", pTotal4(s.get("مشاركون"), s.get("سعر_مشارك"),
                s.get("جولات"), s.get("سعر_جولة")));
        v.put("نصيب_مشارك", pShare4(s.get("مشاركون"),
                s.get("سعر_مشارك"), s.get("جولات"), s.get("سعر_جولة")));
        v.put("جاهز", truthy(s.get("جاهز")));
        return v;
    }
    private static void attendSession(Map<String, Object> s) {
        s.put("حضر", (long) Math.min((int) num(s.get("حصص")),
                (int) num(s.get("حضر")) + 1));
    }
    private static void toggleField(Map<String, Object> s,
                                    String field) {
        s.put(field, !truthy(s.get(field)));
    }
    private static void validateSession(Map<String, Object> s,
                                        String title) {
        need(num(s.get("حصص")) > 0,
                "حصص " + title + " لازم تكون موجبة");
        need(num(s.get("حضر")) >= 0
                && num(s.get("حضر")) <= num(s.get("حصص")),
                "حصص " + title + " المحضورة لازم بين صفر والكل");
        need(num(s.get("سعر")) >= 0,
                "سعر " + title + " ماينفعش سالباً");
    }
    private static void validateRent(Map<String, Object> s,
                                     String title, String unit,
                                     int hoursMax) {
        need(num(s.get("ساعات")) >= 1
                && num(s.get("ساعات")) <= hoursMax,
                "ساعات " + title + " لازم 1.." + hoursMax);
        need(num(s.get("سعر_ساعة")) >= 0 && num(s.get(unit)) > 0,
                "سعر ساعة " + title + " وعدد الوحدات لازم موجبين");
    }
    private static void validateTrip(Map<String, Object> s,
                                     String title, int peopleMax) {
        need(num(s.get("أشخاص")) >= 1
                && num(s.get("أشخاص")) <= peopleMax,
                "أشخاص " + title + " لازم 1.." + peopleMax);
        need(num(s.get("سعر_شخص")) >= 0,
                "سعر شخص " + title + " ماينفعش سالباً");
        need(num(s.get("عربون")) >= 0 && num(s.get("عربون"))
                <= num(pTripTotal(s.get("أشخاص"),
                        s.get("سعر_شخص"))),
                "عربون " + title + " لازم بين صفر والإجمالي");
    }
    private static void validateComposite(Map<String, Object> s,
                                          String title,
                                          int peopleMax) {
        need(num(s.get("مشاركون")) >= 1
                && num(s.get("مشاركون")) <= peopleMax,
                "مشاركو " + title + " لازم 1.." + peopleMax);
        need(num(s.get("سعر_مشارك")) >= 0
                && num(s.get("جولات")) >= 0
                && num(s.get("سعر_جولة")) >= 0,
                "أسعار " + title + " وجولاته ماينفعش سالبة");
    }

    // ---------------- مكونات ED (24) ----------------

    // ميزانية ترميم ساعات برج قروية
    public static Object villageClockTowerBudgetTotal(Object a) {
        return pShareTotal(a, "مبلغ", "amount");
    }
    public static Object villageClockTowerBudgetShare(Object a, Object b) {
        return pShare(a, b);
    }
    public static Object villageClockTowerBudgetLabel(Object a, Object b) {
        return pShareLabel(a, b);
    }
    public static Object villageClockTowerRestorationBudgetChart(ViewGroup parent, Object... args) {
        return chart(parent, args, "رسم_ميزانية_ترميم_ساعات_برج_قروية", "ميزانية ترميم ساعات برج قروية", "schedule", "share", "نسبة", null, v -> validateShare(v, "رسم_ميزانية_ترميم_ساعات_برج_قروية", "ميزانية ترميم ساعات برج قروية", "مبلغ", "amount"));
    }
    public static Object villageClockTowerBudgetValue(Object view) {
        return chartValue(view, "رسم_ميزانية_ترميم_ساعات_برج_قروية", "قيمة_ميزانية_ترميم_ساعات_برج");
    }
    public static Object updateVillageClockTowerBudget(Object view, Object value) {
        return chartUpdate(view, value, "رسم_ميزانية_ترميم_ساعات_برج_قروية", "حدث_ميزانية_ترميم_ساعات_برج", v -> validateShare(v, "رسم_ميزانية_ترميم_ساعات_برج_قروية", "ميزانية ترميم ساعات برج قروية", "مبلغ", "amount"));
    }
    public static Object villageClockTowerBudgetBiggest(Object view) {
        return chartMetric(view, "رسم_ميزانية_ترميم_ساعات_برج_قروية", "أكبر_بند_ترميم_ساعات_برج", "نسبة", false);
    }

    // هدف حفظ أسماء بحيرات أفريقيا العظمى
    public static Object africaGreatLakesDiff(Object a, Object b) {
        return pDiff(a, b);
    }
    public static Object africaGreatLakesPercent(Object a, Object b) {
        return pGoalPercent(a, b);
    }
    public static Object africaGreatLakesDirection(Object a, Object b) {
        return pDirection(a, b);
    }
    public static Object africaGreatLakesNamesGoalChart(ViewGroup parent, Object... args) {
        return chart(parent, args, "رسم_هدف_حفظ_أسماء_بحيرات_أفريقيا_العظمى", "هدف حفظ أسماء بحيرات أفريقيا العظمى", "menu_book", "goal", "هدف", "أنجز", v -> validateGoal(v, "رسم_هدف_حفظ_أسماء_بحيرات_أفريقيا_العظمى"));
    }
    public static Object africaGreatLakesGoalValue(Object view) {
        return chartValue(view, "رسم_هدف_حفظ_أسماء_بحيرات_أفريقيا_العظمى", "قيمة_هدف_بحيرات_أفريقيا");
    }
    public static Object updateAfricaGreatLakesGoal(Object view, Object value) {
        return chartUpdate(view, value, "رسم_هدف_حفظ_أسماء_بحيرات_أفريقيا_العظمى", "حدث_هدف_بحيرات_أفريقيا", v -> validateGoal(v, "رسم_هدف_حفظ_أسماء_بحيرات_أفريقيا_العظمى"));
    }
    public static Object africaGreatLakesGoalBest(Object view) {
        return chartMetric(view, "رسم_هدف_حفظ_أسماء_بحيرات_أفريقيا_العظمى", "أكبر_فرق_بحيرة_أفريقية", "فرق", true);
    }

    // مؤشر وضوح مياه خلجان صخرية
    public static Object rockyBaysClarityGain(Object a, Object b) {
        return pGain(a, b);
    }
    public static Object rockyBaysClarityLevel(Object a) {
        return pLevel(a);
    }
    public static Object rockyBaysClarityAverage(Object a) {
        return pAverage(a, "مؤشر", "index");
    }
    public static Object rockyBaysWaterClarityChart(ViewGroup parent, Object... args) {
        return chart(parent, args, "رسم_مؤشر_وضوح_مياه_خلجان_صخرية", "مؤشر وضوح مياه خلجان صخرية", "water_drop", "index", "مؤشر", null, v -> validateIndex(v, "رسم_مؤشر_وضوح_مياه_خلجان_صخرية", "مؤشر", "index"));
    }
    public static Object rockyBaysClarityValue(Object view) {
        return chartValue(view, "رسم_مؤشر_وضوح_مياه_خلجان_صخرية", "قيمة_وضوح_مياه_خلجان");
    }
    public static Object updateRockyBaysClarity(Object view, Object value) {
        return chartUpdate(view, value, "رسم_مؤشر_وضوح_مياه_خلجان_صخرية", "حدث_وضوح_مياه_خلجان", v -> validateIndex(v, "رسم_مؤشر_وضوح_مياه_خلجان_صخرية", "مؤشر", "index"));
    }
    public static Object rockyBaysClarityTop(Object view) {
        return chartMetric(view, "رسم_مؤشر_وضوح_مياه_خلجان_صخرية", "أعلى_وضوح_مياه_خلجان", "مؤشر", false);
    }

    // ساعات تدريب رقص فلكلوري نوبي
    public static Object nubianDanceTrainingDayTotal(Object a, Object b) {
        return pTotal2(a, b);
    }
    public static Object nubianDanceDrillShare(Object a, Object b) {
        return pShare2(a, b);
    }
    public static Object nubianDanceTrainingDayState(Object a, Object b) {
        return pState2(a, b, 6, 4.5, 3);
    }
    public static Object nubianFolkloreDanceTrainingChart(ViewGroup parent, Object... args) {
        return chart(parent, args, "رسم_ساعات_تدريب_رقص_فلكلوري_نوبي", "ساعات تدريب رقص فلكلوري نوبي", "music_note", "stack", "تدريب_رقص", "تدريب_إيقاع", v -> validateStack(v, "رسم_ساعات_تدريب_رقص_فلكلوري_نوبي", FIELDS_NUBIAN_DANCE, "حصة_تدريب_رقص_نوبي", 6, 4.5, 3));
    }
    public static Object nubianDanceTrainingValue(Object view) {
        return chartValue(view, "رسم_ساعات_تدريب_رقص_فلكلوري_نوبي", "قيمة_تدريب_رقص_نوبي_يوم");
    }
    public static Object updateNubianDanceTraining(Object view, Object value) {
        return chartUpdate(view, value, "رسم_ساعات_تدريب_رقص_فلكلوري_نوبي", "حدث_تدريب_رقص_نوبي", v -> validateStack(v, "رسم_ساعات_تدريب_رقص_فلكلوري_نوبي", FIELDS_NUBIAN_DANCE, "حصة_تدريب_رقص_نوبي", 6, 4.5, 3));
    }
    public static Object nubianDanceTrainingPeakDay(Object view) {
        return chartMetric(view, "رسم_ساعات_تدريب_رقص_فلكلوري_نوبي", "أعلى_تدريب_رقص_نوبي_يوم", "مجموع", false);
    }

    // عرض واجهة متحف ألعاب خشبية قديمة
    public static Object oldWoodenToysMuseumWidthDp(Object a) {
        return tableValue(TABLE_WOODEN_TOYS_MUSEUM, a);
    }
    public static Object oldWoodenToysMuseumFacadeWidthPicker(ViewGroup parent, Object... args) {
        return picker(parent, args, "منتقي_عرض_واجهة_متحف_ألعاب_خشبية_قديمة", "tune", TABLE_WOODEN_TOYS_MUSEUM);
    }
    public static Object oldWoodenToysMuseumWidthValue(Object view) {
        return pickerValue(view, "منتقي_عرض_واجهة_متحف_ألعاب_خشبية_قديمة", "قيمة_عرض_متحف_ألعاب_خشبية");
    }
    public static Object setOldWoodenToysMuseumWidth(Object view, Object value) {
        return setPicker(view, value, "منتقي_عرض_واجهة_متحف_ألعاب_خشبية_قديمة", "عين_عرض_متحف_ألعاب_خشبية", TABLE_WOODEN_TOYS_MUSEUM);
    }
    public static Object oldWoodenToysMuseumWidthOf(Object view) {
        return tableValue(TABLE_WOODEN_TOYS_MUSEUM, pickerValue(view, "منتقي_عرض_واجهة_متحف_ألعاب_خشبية_قديمة", "عرض_متحف_ألعاب_خشبية_منتقي"));
    }

    // استدارة بطاقة مهرجان تمر واحات
    public static Object oasisDatesFestivalCardRadiusDp(Object a) {
        return tableValue(TABLE_OASIS_DATES_FESTIVAL, a);
    }
    public static Object oasisDatesFestivalCardRadiusPicker(ViewGroup parent, Object... args) {
        return picker(parent, args, "منتقي_استدارة_بطاقة_مهرجان_تمر_واحات", "celebration", TABLE_OASIS_DATES_FESTIVAL);
    }
    public static Object oasisDatesFestivalCardRadiusValue(Object view) {
        return pickerValue(view, "منتقي_استدارة_بطاقة_مهرجان_تمر_واحات", "قيمة_استدارة_بطاقة_مهرجان_تمر");
    }
    public static Object setOasisDatesFestivalCardRadius(Object view, Object value) {
        return setPicker(view, value, "منتقي_استدارة_بطاقة_مهرجان_تمر_واحات", "عين_استدارة_بطاقة_مهرجان_تمر", TABLE_OASIS_DATES_FESTIVAL);
    }
    public static Object oasisDatesFestivalCardRadiusOf(Object view) {
        return tableValue(TABLE_OASIS_DATES_FESTIVAL, pickerValue(view, "منتقي_استدارة_بطاقة_مهرجان_تمر_واحات", "استدارة_بطاقة_مهرجان_تمر_منتقي"));
    }

    // حشوة قائمة مكتبة خرائط بحرية نادرة
    public static Object rareNauticalMapsLibraryPaddingDp(Object a) {
        return tableValue(TABLE_NAUTICAL_MAPS_LIBRARY, a);
    }
    public static Object rareNauticalMapsLibraryListPaddingPicker(ViewGroup parent, Object... args) {
        return picker(parent, args, "منتقي_حشوة_قائمة_مكتبة_خرائط_بحرية_نادرة", "map", TABLE_NAUTICAL_MAPS_LIBRARY);
    }
    public static Object rareNauticalMapsLibraryPaddingValue(Object view) {
        return pickerValue(view, "منتقي_حشوة_قائمة_مكتبة_خرائط_بحرية_نادرة", "قيمة_حشوة_قائمة_مكتبة_خرائط_بحرية");
    }
    public static Object setRareNauticalMapsLibraryPadding(Object view, Object value) {
        return setPicker(view, value, "منتقي_حشوة_قائمة_مكتبة_خرائط_بحرية_نادرة", "عين_حشوة_قائمة_مكتبة_خرائط_بحرية", TABLE_NAUTICAL_MAPS_LIBRARY);
    }
    public static Object rareNauticalMapsLibraryPaddingOf(Object view) {
        return tableValue(TABLE_NAUTICAL_MAPS_LIBRARY, pickerValue(view, "منتقي_حشوة_قائمة_مكتبة_خرائط_بحرية_نادرة", "حشوة_قائمة_مكتبة_خرائط_بحرية_منتقي"));
    }

    // حجم أيقونة لوحة منارة ساحلية حجرية
    public static Object stoneLighthousePanelIconSizeDp(Object a) {
        return tableValue(TABLE_STONE_LIGHTHOUSE_PANEL, a);
    }
    public static Object stoneCoastalLighthousePanelIconSizePicker(ViewGroup parent, Object... args) {
        return picker(parent, args, "منتقي_حجم_أيقونة_لوحة_منارة_ساحلية_حجرية", "lightbulb", TABLE_STONE_LIGHTHOUSE_PANEL);
    }
    public static Object stoneLighthousePanelIconSizeValue(Object view) {
        return pickerValue(view, "منتقي_حجم_أيقونة_لوحة_منارة_ساحلية_حجرية", "قيمة_حجم_أيقونة_لوحة_منارة_حجرية");
    }
    public static Object setStoneLighthousePanelIconSize(Object view, Object value) {
        return setPicker(view, value, "منتقي_حجم_أيقونة_لوحة_منارة_ساحلية_حجرية", "عين_حجم_أيقونة_لوحة_منارة_حجرية", TABLE_STONE_LIGHTHOUSE_PANEL);
    }
    public static Object stoneLighthousePanelIconSizeOf(Object view) {
        return tableValue(TABLE_STONE_LIGHTHOUSE_PANEL, pickerValue(view, "منتقي_حجم_أيقونة_لوحة_منارة_ساحلية_حجرية", "حجم_أيقونة_لوحة_منارة_حجرية_منتقي"));
    }

    // رمز حارس منارة ساحلية
    public static Object normalizeCoastalLighthouseKeeperCode(Object a) {
        return pNormalize(a);
    }
    public static Object isValidCoastalLighthouseKeeperCode(Object a) {
        return pValid(a);
    }
    public static Object coastalLighthouseKeeperCodeNumber(Object a) {
        return pCodeNumber(a);
    }
    public static Object coastalLighthouseKeeperCodeInput(ViewGroup parent, Object... args) {
        return codeInput(parent, args, "حقل_رمز_حارس_منارة_ساحلية", "key", "رمز حارس منارة ساحلية");
    }
    public static Object coastalLighthouseKeeperCodeValue(Object view) {
        return codeValue(view, "حقل_رمز_حارس_منارة_ساحلية", "قيمة_رمز_حارس_منارة");
    }
    public static Object setCoastalLighthouseKeeperCode(Object view, Object value) {
        return setCode(view, value, "حقل_رمز_حارس_منارة_ساحلية", "عين_رمز_حارس_منارة", "رمز حارس منارة ساحلية");
    }
    public static Object coastalLighthouseKeeperCodeValid(Object view) {
        return pValid(codeValue(view, "حقل_رمز_حارس_منارة_ساحلية", "هل_رمز_حارس_منارة_صحيح"));
    }

    // طول عصا دفع قارب قنوات ضيقة
    public static Object narrowCanalBoatPoleLengthLabel(Object a) {
        return pLengthLabel(a, 180, 320, 210, 250, 290);
    }
    public static Object narrowCanalBoatPoleLengthLeft(Object a) {
        return pLengthLeft(a, 250);
    }
    public static Object narrowCanalBoatPoleLengthInput(ViewGroup parent, Object... args) {
        return lengthInput(parent, args, "حقل_طول_عصا_دفع_قارب_قنوات_ضيقة", "straighten", "طول عصا دفع قارب قنوات ضيقة", 180, 320, 250, 210, 250, 290);
    }
    public static Object narrowCanalBoatPoleLengthValue(Object view) {
        return lengthValue(view, "حقل_طول_عصا_دفع_قارب_قنوات_ضيقة", "قيمة_طول_عصا_دفع_قارب", 180, 320, 250, 210, 250, 290);
    }
    public static Object setNarrowCanalBoatPoleLength(Object view, Object value) {
        return setLength(view, value, "حقل_طول_عصا_دفع_قارب_قنوات_ضيقة", "عين_طول_عصا_دفع_قارب", "طول عصا دفع قارب قنوات ضيقة", 180, 320, 250, 210, 250, 290);
    }
    public static Object narrowCanalBoatPoleLengthLabelOf(Object view) {
        return lengthValue(view, "حقل_طول_عصا_دفع_قارب_قنوات_ضيقة", "وصف_طول_عصا_دفع_قارب_حقل", 180, 320, 250, 210, 250, 290) instanceof Map ? ((Map<?, ?>) lengthValue(view, "حقل_طول_عصا_دفع_قارب_قنوات_ضيقة", "وصف_طول_عصا_دفع_قارب_حقل", 180, 320, 250, 210, 250, 290)).get("وصف") : null;
    }

    // حصص تعليم نحت خشب أبنوسي
    public static Object ebonyCarvingSessionsLeft(Object a, Object b) {
        return pLeft(a, b);
    }
    public static Object ebonyCarvingSessionPrice(Object a, Object b) {
        return pPrice(a, b);
    }
    public static Object ebonyWoodCarvingLessonsCard(ViewGroup parent, Object... args) {
        return cardCreate(parent, args, "بطاقة_حصص_تعليم_نحت_خشب_أبنوسي", "carpenter", new String[]{"حصص", "حضر", "سعر"}, new Object[]{14L, 0L, 0L}, SahlWaveED::sessionValue, "احضر", SahlWaveED::attendSession, false, null, s -> validateSession(s, "حصص تعليم نحت خشب أبنوسي"));
    }
    public static Object ebonyCarvingValue(Object view) {
        return cardValueOf(view, "بطاقة_حصص_تعليم_نحت_خشب_أبنوسي", "قيمة_نحت_أبنوسي", SahlWaveED::sessionValue);
    }
    public static Object attendEbonyCarving(Object view) {
        return cardAct(view, "بطاقة_حصص_تعليم_نحت_خشب_أبنوسي", "احضر_حصة_نحت_أبنوسي", SahlWaveED::sessionValue, SahlWaveED::attendSession, false, null);
    }
    public static Object ebonyCarvingLeftOf(Object view) {
        return pLeft(cardState(view, "بطاقة_حصص_تعليم_نحت_خشب_أبنوسي", "باقي_نحت_أبنوسي_بطاقة").get("حصص"), cardState(view, "بطاقة_حصص_تعليم_نحت_خشب_أبنوسي", "باقي_نحت_أبنوسي_بطاقة").get("حضر"));
    }

    // عدة مراقبة اقتران كواكب فجرية
    public static Object planetsConjunctionKitMissing(Object a) {
        return pMissing(a, FIELDS_PLANETS_CONJUNCTION);
    }
    public static Object planetsConjunctionKitPercent(Object a) {
        return pBoardPercent(a, FIELDS_PLANETS_CONJUNCTION);
    }
    public static Object dawnPlanetsConjunctionKitBoard(ViewGroup parent, Object... args) {
        return board(parent, args, "لوحة_تجهيز_عدة_مراقبة_اقتران_كواكب_فجرية", "عدة مراقبة اقتران كواكب فجرية", "telescope", FIELDS_PLANETS_CONJUNCTION, v -> validateBoard(v, "لوحة_تجهيز_عدة_مراقبة_اقتران_كواكب_فجرية", "عدة مراقبة اقتران كواكب فجرية", FIELDS_PLANETS_CONJUNCTION), "جهز");
    }
    public static Object planetsConjunctionKitValue(Object view) {
        return chartValue(view, "لوحة_تجهيز_عدة_مراقبة_اقتران_كواكب_فجرية", "قيمة_عدة_اقتران_كواكب");
    }
    public static Object advancePlanetsConjunctionKit(Object view, Object value, Object... amount) {
        return boardAdvance(view, value, amount, "لوحة_تجهيز_عدة_مراقبة_اقتران_كواكب_فجرية", "جهز_غرض_اقتران_كواكب", FIELDS_PLANETS_CONJUNCTION, v -> validateBoard(v, "لوحة_تجهيز_عدة_مراقبة_اقتران_كواكب_فجرية", "عدة مراقبة اقتران كواكب فجرية", FIELDS_PLANETS_CONJUNCTION));
    }
    public static Object planetsConjunctionKitMissingOf(Object view) {
        return pMissing(chartValue(view, "لوحة_تجهيز_عدة_مراقبة_اقتران_كواكب_فجرية", "ناقص_عدة_اقتران_كواكب_لوحة"), FIELDS_PLANETS_CONJUNCTION);
    }

    // مسرح عرائس ورقية ملونة
    public static Object paperPuppetsTheatreTotal(Object a, Object b, Object c) {
        return pTotal3(a, b, c);
    }
    public static Object paperPuppetsTheatreShare(Object a, Object b, Object c) {
        return pShare3(a, b, c);
    }
    public static Object colorfulPaperPuppetsTheatreCard(ViewGroup parent, Object... args) {
        return cardCreate(parent, args, "بطاقة_استئجار_مسرح_عرائس_ورقية_ملونة", "theater_comedy", new String[]{"ساعات", "سعر_ساعة", "قاعات", "جاهز"}, new Object[]{2L, 0L, 1L, false}, s -> rentValue(s, "قاعات", "جاهز"), "بدل جاهز", s -> toggleField(s, "جاهز"), true, "جاهز", s -> validateRent(s, "مسرح عرائس ورقية ملونة", "قاعات", 10));
    }
    public static Object paperPuppetsTheatreValue(Object view) {
        return cardValueOf(view, "بطاقة_استئجار_مسرح_عرائس_ورقية_ملونة", "قيمة_مسرح_عرائس_ورقية", s -> rentValue(s, "قاعات", "جاهز"));
    }
    public static Object togglePaperPuppetsTheatreReady(Object view) {
        return cardAct(view, "بطاقة_استئجار_مسرح_عرائس_ورقية_ملونة", "بدل_جاهزية_مسرح_عرائس", s -> rentValue(s, "قاعات", "جاهز"), s -> toggleField(s, "جاهز"), true, "جاهز");
    }
    public static Object paperPuppetsTheatreTotalOf(Object view) {
        return pTotal3(cardState(view, "بطاقة_استئجار_مسرح_عرائس_ورقية_ملونة", "إجمالي_مسرح_عرائس_ورقية_بطاقة").get("ساعات"), cardState(view, "بطاقة_استئجار_مسرح_عرائس_ورقية_ملونة", "إجمالي_مسرح_عرائس_ورقية_بطاقة").get("سعر_ساعة"), cardState(view, "بطاقة_استئجار_مسرح_عرائس_ورقية_ملونة", "إجمالي_مسرح_عرائس_ورقية_بطاقة").get("قاعات"));
    }

    // أدراج طوابع بريدية تذكارية
    public static Object postageStampsDrawersMissing(Object a) {
        return pMissing(a, FIELDS_STAMPS_DRAWERS);
    }
    public static Object postageStampsDrawersPercent(Object a) {
        return pBoardPercent(a, FIELDS_STAMPS_DRAWERS);
    }
    public static Object commemorativePostageStampsDrawersBoard(ViewGroup parent, Object... args) {
        return board(parent, args, "لوحة_تنظيم_أدراج_طوابع_بريدية_تذكارية", "أدراج طوابع بريدية تذكارية", "mail", FIELDS_STAMPS_DRAWERS, v -> validateBoard(v, "لوحة_تنظيم_أدراج_طوابع_بريدية_تذكارية", "أدراج طوابع بريدية تذكارية", FIELDS_STAMPS_DRAWERS), "رتب");
    }
    public static Object postageStampsDrawersValue(Object view) {
        return chartValue(view, "لوحة_تنظيم_أدراج_طوابع_بريدية_تذكارية", "قيمة_أدراج_طوابع_بريدية");
    }
    public static Object advancePostageStampsDrawers(Object view, Object value, Object... amount) {
        return boardAdvance(view, value, amount, "لوحة_تنظيم_أدراج_طوابع_بريدية_تذكارية", "رتب_درج_طوابع_بريدية", FIELDS_STAMPS_DRAWERS, v -> validateBoard(v, "لوحة_تنظيم_أدراج_طوابع_بريدية_تذكارية", "أدراج طوابع بريدية تذكارية", FIELDS_STAMPS_DRAWERS));
    }
    public static Object postageStampsDrawersMissingOf(Object view) {
        return pMissing(chartValue(view, "لوحة_تنظيم_أدراج_طوابع_بريدية_تذكارية", "ناقص_أدراج_طوابع_بريدية_لوحة"), FIELDS_STAMPS_DRAWERS);
    }

    // ورش صناعة فخار فيومي
    public static Object fayoumPotterySessionsLeft(Object a, Object b) {
        return pLeft(a, b);
    }
    public static Object fayoumPotterySessionPrice(Object a, Object b) {
        return pPrice(a, b);
    }
    public static Object fayoumPotteryMakingWorkshopsCard(ViewGroup parent, Object... args) {
        return cardCreate(parent, args, "بطاقة_ورش_صناعة_فخار_فيومي", "palette", new String[]{"حصص", "حضر", "سعر"}, new Object[]{18L, 0L, 0L}, SahlWaveED::sessionValue, "احضر", SahlWaveED::attendSession, false, null, s -> validateSession(s, "ورش صناعة فخار فيومي"));
    }
    public static Object fayoumPotteryValue(Object view) {
        return cardValueOf(view, "بطاقة_ورش_صناعة_فخار_فيومي", "قيمة_فخار_فيومي", SahlWaveED::sessionValue);
    }
    public static Object attendFayoumPottery(Object view) {
        return cardAct(view, "بطاقة_ورش_صناعة_فخار_فيومي", "احضر_ورشة_فخار_فيومي", SahlWaveED::sessionValue, SahlWaveED::attendSession, false, null);
    }
    public static Object fayoumPotteryLeftOf(Object view) {
        return pLeft(cardState(view, "بطاقة_ورش_صناعة_فخار_فيومي", "باقي_فخار_فيومي_بطاقة").get("حصص"), cardState(view, "بطاقة_ورش_صناعة_فخار_فيومي", "باقي_فخار_فيومي_بطاقة").get("حضر"));
    }

    // صناديق أعشاب طبية جبلية
    public static Object mountainHerbsBoxesMissing(Object a) {
        return pMissing(a, FIELDS_MOUNTAIN_HERBS);
    }
    public static Object mountainHerbsBoxesPercent(Object a) {
        return pBoardPercent(a, FIELDS_MOUNTAIN_HERBS);
    }
    public static Object mountainMedicinalHerbsBoxesBoard(ViewGroup parent, Object... args) {
        return board(parent, args, "لوحة_جرد_صناديق_أعشاب_طبية_جبلية", "صناديق أعشاب طبية جبلية", "eco", FIELDS_MOUNTAIN_HERBS, v -> validateBoard(v, "لوحة_جرد_صناديق_أعشاب_طبية_جبلية", "صناديق أعشاب طبية جبلية", FIELDS_MOUNTAIN_HERBS), "وفر");
    }
    public static Object mountainHerbsBoxesValue(Object view) {
        return chartValue(view, "لوحة_جرد_صناديق_أعشاب_طبية_جبلية", "قيمة_صناديق_أعشاب_جبلية");
    }
    public static Object advanceMountainHerbsBoxes(Object view, Object value, Object... amount) {
        return boardAdvance(view, value, amount, "لوحة_جرد_صناديق_أعشاب_طبية_جبلية", "وفر_صندوق_أعشاب_جبلية", FIELDS_MOUNTAIN_HERBS, v -> validateBoard(v, "لوحة_جرد_صناديق_أعشاب_طبية_جبلية", "صناديق أعشاب طبية جبلية", FIELDS_MOUNTAIN_HERBS));
    }
    public static Object mountainHerbsBoxesMissingOf(Object view) {
        return pMissing(chartValue(view, "لوحة_جرد_صناديق_أعشاب_طبية_جبلية", "ناقص_صناديق_أعشاب_جبلية_لوحة"), FIELDS_MOUNTAIN_HERBS);
    }

    // ورش نسج سجاد حريري يدوي
    public static Object silkCarpetWeavingSessionsLeft(Object a, Object b) {
        return pLeft(a, b);
    }
    public static Object silkCarpetWeavingSessionPrice(Object a, Object b) {
        return pPrice(a, b);
    }
    public static Object handmadeSilkCarpetWeavingWorkshopsCard(ViewGroup parent, Object... args) {
        return cardCreate(parent, args, "بطاقة_ورش_نسج_سجاد_حريري_يدوي", "grid_view", new String[]{"حصص", "حضر", "سعر"}, new Object[]{22L, 0L, 0L}, SahlWaveED::sessionValue, "احضر", SahlWaveED::attendSession, false, null, s -> validateSession(s, "ورش نسج سجاد حريري يدوي"));
    }
    public static Object silkCarpetWeavingValue(Object view) {
        return cardValueOf(view, "بطاقة_ورش_نسج_سجاد_حريري_يدوي", "قيمة_سجاد_حريري", SahlWaveED::sessionValue);
    }
    public static Object attendSilkCarpetWeaving(Object view) {
        return cardAct(view, "بطاقة_ورش_نسج_سجاد_حريري_يدوي", "احضر_ورشة_نسج_سجاد_حريري", SahlWaveED::sessionValue, SahlWaveED::attendSession, false, null);
    }
    public static Object silkCarpetWeavingLeftOf(Object view) {
        return pLeft(cardState(view, "بطاقة_ورش_نسج_سجاد_حريري_يدوي", "باقي_سجاد_حريري_بطاقة").get("حصص"), cardState(view, "بطاقة_ورش_نسج_سجاد_حريري_يدوي", "باقي_سجاد_حريري_بطاقة").get("حضر"));
    }

    // حفظ أسماء براكين جزر نائية
    public static Object islandVolcanoesNamesMissing(Object a) {
        return pMissing(a, FIELDS_ISLAND_VOLCANOES);
    }
    public static Object islandVolcanoesNamesPercent(Object a) {
        return pBoardPercent(a, FIELDS_ISLAND_VOLCANOES);
    }
    public static Object remoteIslandVolcanoesNamesBoard(ViewGroup parent, Object... args) {
        return board(parent, args, "لوحة_متابعة_حفظ_أسماء_براكين_جزر_نائية", "حفظ أسماء براكين جزر نائية", "volcano", FIELDS_ISLAND_VOLCANOES, v -> validateBoard(v, "لوحة_متابعة_حفظ_أسماء_براكين_جزر_نائية", "حفظ أسماء براكين جزر نائية", FIELDS_ISLAND_VOLCANOES), "تقدم");
    }
    public static Object islandVolcanoesNamesValue(Object view) {
        return chartValue(view, "لوحة_متابعة_حفظ_أسماء_براكين_جزر_نائية", "قيمة_أسماء_براكين_جزر");
    }
    public static Object advanceIslandVolcanoesNames(Object view, Object value, Object... amount) {
        return boardAdvance(view, value, amount, "لوحة_متابعة_حفظ_أسماء_براكين_جزر_نائية", "تقدم_اسم_بركان_جزيرة", FIELDS_ISLAND_VOLCANOES, v -> validateBoard(v, "لوحة_متابعة_حفظ_أسماء_براكين_جزر_نائية", "حفظ أسماء براكين جزر نائية", FIELDS_ISLAND_VOLCANOES));
    }
    public static Object islandVolcanoesNamesMissingOf(Object view) {
        return pMissing(chartValue(view, "لوحة_متابعة_حفظ_أسماء_براكين_جزر_نائية", "ناقص_أسماء_براكين_جزر_لوحة"), FIELDS_ISLAND_VOLCANOES);
    }

    // رحلة طائرة شراعية خفيفة ساحلية
    public static Object coastalGliderTripTotal(Object a, Object b) {
        return pTripTotal(a, b);
    }
    public static Object coastalGliderTripBalance(Object a, Object b, Object c) {
        return pTripBalance(a, b, c);
    }
    public static Object coastalLightGliderTripCard(ViewGroup parent, Object... args) {
        return cardCreate(parent, args, "بطاقة_رحلة_طائرة_شراعية_خفيفة_ساحلية", "flight", new String[]{"أشخاص", "سعر_شخص", "عربون", "مؤكد"}, new Object[]{2L, 0L, 0L, false}, SahlWaveED::tripValue, "بدل التأكيد", s -> toggleField(s, "مؤكد"), true, "مؤكد", s -> validateTrip(s, "رحلة طائرة شراعية خفيفة ساحلية", 6));
    }
    public static Object coastalGliderTripValue(Object view) {
        return cardValueOf(view, "بطاقة_رحلة_طائرة_شراعية_خفيفة_ساحلية", "قيمة_رحلة_شراعية", SahlWaveED::tripValue);
    }
    public static Object toggleCoastalGliderTripConfirm(Object view) {
        return cardAct(view, "بطاقة_رحلة_طائرة_شراعية_خفيفة_ساحلية", "بدل_تأكيد_رحلة_شراعية", SahlWaveED::tripValue, s -> toggleField(s, "مؤكد"), true, "مؤكد");
    }
    public static Object coastalGliderTripBalanceOf(Object view) {
        return pTripBalance(cardState(view, "بطاقة_رحلة_طائرة_شراعية_خفيفة_ساحلية", "باقي_رحلة_شراعية_بطاقة").get("أشخاص"), cardState(view, "بطاقة_رحلة_طائرة_شراعية_خفيفة_ساحلية", "باقي_رحلة_شراعية_بطاقة").get("سعر_شخص"), cardState(view, "بطاقة_رحلة_طائرة_شراعية_خفيفة_ساحلية", "باقي_رحلة_شراعية_بطاقة").get("عربون"));
    }

    // عينات أصداف بحرية ملونة
    public static Object seaShellsSamplesMissing(Object a) {
        return pMissing(a, FIELDS_SEA_SHELLS);
    }
    public static Object seaShellsSamplesPercent(Object a) {
        return pBoardPercent(a, FIELDS_SEA_SHELLS);
    }
    public static Object colorfulSeaShellsSamplesBoard(ViewGroup parent, Object... args) {
        return board(parent, args, "لوحة_ترتيب_عينات_أصداف_بحرية_ملونة", "عينات أصداف بحرية ملونة", "waves", FIELDS_SEA_SHELLS, v -> validateBoard(v, "لوحة_ترتيب_عينات_أصداف_بحرية_ملونة", "عينات أصداف بحرية ملونة", FIELDS_SEA_SHELLS), "رتب");
    }
    public static Object seaShellsSamplesValue(Object view) {
        return chartValue(view, "لوحة_ترتيب_عينات_أصداف_بحرية_ملونة", "قيمة_عينات_أصداف_بحرية");
    }
    public static Object advanceSeaShellsSamples(Object view, Object value, Object... amount) {
        return boardAdvance(view, value, amount, "لوحة_ترتيب_عينات_أصداف_بحرية_ملونة", "رتب_عينة_صدفة_بحرية", FIELDS_SEA_SHELLS, v -> validateBoard(v, "لوحة_ترتيب_عينات_أصداف_بحرية_ملونة", "عينات أصداف بحرية ملونة", FIELDS_SEA_SHELLS));
    }
    public static Object seaShellsSamplesMissingOf(Object view) {
        return pMissing(chartValue(view, "لوحة_ترتيب_عينات_أصداف_بحرية_ملونة", "ناقص_عينات_أصداف_بحرية_لوحة"), FIELDS_SEA_SHELLS);
    }

    // ملعب كروكيه عشبي هادئ
    public static Object croquetCourtTotal(Object a, Object b, Object c, Object d) {
        return pTotal4(a, b, c, d);
    }
    public static Object croquetCourtPlayerShare(Object a, Object b, Object c, Object d) {
        return pShare4(a, b, c, d);
    }
    public static Object quietGrassCroquetCourtCard(ViewGroup parent, Object... args) {
        return cardCreate(parent, args, "بطاقة_حجز_ملعب_كروكيه_عشبي_هادئ", "sports_tennis", new String[]{"مشاركون", "سعر_مشارك", "جولات", "سعر_جولة", "جاهز"}, new Object[]{4L, 0L, 0L, 0L, false}, SahlWaveED::compositeValue, "بدل الجاهزية", s -> toggleField(s, "جاهز"), true, "جاهز", s -> validateComposite(s, "ملعب كروكيه عشبي هادئ", 16));
    }
    public static Object croquetCourtValue(Object view) {
        return cardValueOf(view, "بطاقة_حجز_ملعب_كروكيه_عشبي_هادئ", "قيمة_ملعب_كروكيه", SahlWaveED::compositeValue);
    }
    public static Object toggleCroquetCourtReady(Object view) {
        return cardAct(view, "بطاقة_حجز_ملعب_كروكيه_عشبي_هادئ", "بدل_جاهزية_ملعب_كروكيه", SahlWaveED::compositeValue, s -> toggleField(s, "جاهز"), true, "جاهز");
    }
    public static Object croquetCourtTotalOf(Object view) {
        return pTotal4(cardState(view, "بطاقة_حجز_ملعب_كروكيه_عشبي_هادئ", "إجمالي_ملعب_كروكيه_بطاقة").get("مشاركون"), cardState(view, "بطاقة_حجز_ملعب_كروكيه_عشبي_هادئ", "إجمالي_ملعب_كروكيه_بطاقة").get("سعر_مشارك"), cardState(view, "بطاقة_حجز_ملعب_كروكيه_عشبي_هادئ", "إجمالي_ملعب_كروكيه_بطاقة").get("جولات"), cardState(view, "بطاقة_حجز_ملعب_كروكيه_عشبي_هادئ", "إجمالي_ملعب_كروكيه_بطاقة").get("سعر_جولة"));
    }

    // عدة تتبع مذنبات بعيدة خافتة
    public static Object faintCometsKitMissing(Object a) {
        return pMissing(a, FIELDS_FAINT_COMETS);
    }
    public static Object faintCometsKitPercent(Object a) {
        return pBoardPercent(a, FIELDS_FAINT_COMETS);
    }
    public static Object faintDistantCometsTrackingKitBoard(ViewGroup parent, Object... args) {
        return board(parent, args, "لوحة_تجهيز_عدة_تتبع_مذنبات_بعيدة_خافتة", "عدة تتبع مذنبات بعيدة خافتة", "nightlight", FIELDS_FAINT_COMETS, v -> validateBoard(v, "لوحة_تجهيز_عدة_تتبع_مذنبات_بعيدة_خافتة", "عدة تتبع مذنبات بعيدة خافتة", FIELDS_FAINT_COMETS), "جهز");
    }
    public static Object faintCometsKitValue(Object view) {
        return chartValue(view, "لوحة_تجهيز_عدة_تتبع_مذنبات_بعيدة_خافتة", "قيمة_عدة_تتبع_مذنبات");
    }
    public static Object advanceFaintCometsKit(Object view, Object value, Object... amount) {
        return boardAdvance(view, value, amount, "لوحة_تجهيز_عدة_تتبع_مذنبات_بعيدة_خافتة", "جهز_غرض_تتبع_مذنبات", FIELDS_FAINT_COMETS, v -> validateBoard(v, "لوحة_تجهيز_عدة_تتبع_مذنبات_بعيدة_خافتة", "عدة تتبع مذنبات بعيدة خافتة", FIELDS_FAINT_COMETS));
    }
    public static Object faintCometsKitMissingOf(Object view) {
        return pMissing(chartValue(view, "لوحة_تجهيز_عدة_تتبع_مذنبات_بعيدة_خافتة", "ناقص_عدة_تتبع_مذنبات_لوحة"), FIELDS_FAINT_COMETS);
    }

    // استوديو دوبلاج رسوم متحركة
    public static Object cartoonDubbingStudioTotal(Object a, Object b, Object c) {
        return pTotal3(a, b, c);
    }
    public static Object cartoonDubbingStudioShare(Object a, Object b, Object c) {
        return pShare3(a, b, c);
    }
    public static Object cartoonDubbingStudioCard(ViewGroup parent, Object... args) {
        return cardCreate(parent, args, "بطاقة_حجز_استوديو_دوبلاج_رسوم_متحركة", "mic", new String[]{"ساعات", "سعر_ساعة", "غرف", "مؤكد"}, new Object[]{2L, 0L, 1L, false}, s -> rentValue(s, "غرف", "مؤكد"), "بدل مؤكد", s -> toggleField(s, "مؤكد"), true, "مؤكد", s -> validateRent(s, "استوديو دوبلاج رسوم متحركة", "غرف", 10));
    }
    public static Object cartoonDubbingStudioValue(Object view) {
        return cardValueOf(view, "بطاقة_حجز_استوديو_دوبلاج_رسوم_متحركة", "قيمة_استوديو_دوبلاج_رسوم", s -> rentValue(s, "غرف", "مؤكد"));
    }
    public static Object toggleCartoonDubbingStudioReady(Object view) {
        return cardAct(view, "بطاقة_حجز_استوديو_دوبلاج_رسوم_متحركة", "بدل_تأكيد_استوديو_دوبلاج", s -> rentValue(s, "غرف", "مؤكد"), s -> toggleField(s, "مؤكد"), true, "مؤكد");
    }
    public static Object cartoonDubbingStudioTotalOf(Object view) {
        return pTotal3(cardState(view, "بطاقة_حجز_استوديو_دوبلاج_رسوم_متحركة", "إجمالي_استوديو_دوبلاج_رسوم_بطاقة").get("ساعات"), cardState(view, "بطاقة_حجز_استوديو_دوبلاج_رسوم_متحركة", "إجمالي_استوديو_دوبلاج_رسوم_بطاقة").get("سعر_ساعة"), cardState(view, "بطاقة_حجز_استوديو_دوبلاج_رسوم_متحركة", "إجمالي_استوديو_دوبلاج_رسوم_بطاقة").get("غرف"));
    }

    // فحص حبال رافعات موانئ صغيرة
    public static Object harborCraneRopesChecksOverdue(Object a) {
        return pOverdue(a);
    }
    public static Object harborCraneRopeCheckNext(Object a) {
        return pNextDue(a);
    }
    public static Object smallHarborsCraneRopesCheckBoard(ViewGroup parent, Object... args) {
        return dueBoard(parent, args, "لوحة_فحص_حبال_رافعات_موانئ_صغيرة", "فحص حبال رافعات موانئ صغيرة", "anchor", v -> validateDue(v, "لوحة_فحص_حبال_رافعات_موانئ_صغيرة"));
    }
    public static Object harborCraneRopesCheckValue(Object view) {
        return chartValue(view, "لوحة_فحص_حبال_رافعات_موانئ_صغيرة", "قيمة_لوحة_حبال_رافعات");
    }
    public static Object toggleHarborCraneRopeDone(Object view, Object value) {
        return dueToggle(view, value, "لوحة_فحص_حبال_رافعات_موانئ_صغيرة", "بدل_تم_فحص_حبل_رافعة", v -> validateDue(v, "لوحة_فحص_حبال_رافعات_موانئ_صغيرة"));
    }
    public static Object harborCraneRopesOverdueOf(Object view) {
        return pOverdue(chartValue(view, "لوحة_فحص_حبال_رافعات_موانئ_صغيرة", "متأخرات_فحص_حبال_رافعات_لوحة"));
    }

    public static Object androidEdComponents() {
        return new ArrayList<>(Arrays.asList("رسم_ميزانية_ترميم_ساعات_برج_قروية", "رسم_هدف_حفظ_أسماء_بحيرات_أفريقيا_العظمى", "رسم_مؤشر_وضوح_مياه_خلجان_صخرية", "رسم_ساعات_تدريب_رقص_فلكلوري_نوبي", "منتقي_عرض_واجهة_متحف_ألعاب_خشبية_قديمة", "منتقي_استدارة_بطاقة_مهرجان_تمر_واحات", "منتقي_حشوة_قائمة_مكتبة_خرائط_بحرية_نادرة", "منتقي_حجم_أيقونة_لوحة_منارة_ساحلية_حجرية", "حقل_رمز_حارس_منارة_ساحلية", "حقل_طول_عصا_دفع_قارب_قنوات_ضيقة", "بطاقة_حصص_تعليم_نحت_خشب_أبنوسي", "لوحة_تجهيز_عدة_مراقبة_اقتران_كواكب_فجرية", "بطاقة_استئجار_مسرح_عرائس_ورقية_ملونة", "لوحة_تنظيم_أدراج_طوابع_بريدية_تذكارية", "بطاقة_ورش_صناعة_فخار_فيومي", "لوحة_جرد_صناديق_أعشاب_طبية_جبلية", "بطاقة_ورش_نسج_سجاد_حريري_يدوي", "لوحة_متابعة_حفظ_أسماء_براكين_جزر_نائية", "بطاقة_رحلة_طائرة_شراعية_خفيفة_ساحلية", "لوحة_ترتيب_عينات_أصداف_بحرية_ملونة", "بطاقة_حجز_ملعب_كروكيه_عشبي_هادئ", "لوحة_تجهيز_عدة_تتبع_مذنبات_بعيدة_خافتة", "بطاقة_حجز_استوديو_دوبلاج_رسوم_متحركة", "لوحة_فحص_حبال_رافعات_موانئ_صغيرة"));
    }
}
