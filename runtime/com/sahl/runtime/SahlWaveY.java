package com.sahl.runtime;

import android.app.Activity;
import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.RippleDrawable;
import android.text.Editable;
import android.text.InputType;
import android.text.TextWatcher;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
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
 * موجة Y — أندرويد وتصميم: رسوم سداسيات كثافة وأقواس ارتباط
 * ومنحنى نبض ومصفوفة أوقات (Canvas)، منتقيات وضع تركيز وحجم
 * بطاقة واستدارة زوايا وكثافة واجهة، حقلا رقم طلب ومسار ملف،
 * بطاقات زجاجية مترو وملعب ودراجة ودرس موسيقى وقهوة وسينما،
 * ولوحات مزاج وروتين صباحي وشرب ماء وجلسات تركيز.
 * نفس دلالات wave_y.py.
 * حدود: البطاقات واللوحات حالة وحسابات محلية من بيانات
 * معطاة، مش مترو ولا ملعب ولا سينما ولا خدمة حقيقية،
 * ومفيش حجز ولا دفع ولا تتبع ولا قياس صحي؛ منتقيات الحجم
 * والاستدارة والكثافة قيم تصميم معلنة مش تغيير تلقائي لكل
 * الواجهة؛ حقل مسار الملف بينضف نصاً بس ومابيفتحش ملفاً؛
 * الزجاج تدرج شفاف بلمعة وحدود، والضبابية الحقيقية في
 * زجاج_سائل (موجة 13) على API 31+.
 */
public final class SahlWaveY {
    private SahlWaveY() {}

    private static final int[] PALETTE = {
        0xFF256B57, 0xFF4E8A74, 0xFF8A6D3B,
        0xFF2C6E7F, 0xFF7FB894, 0xFFB08968,
        0xFF5B7A6F, 0xFF9C7B54};
    private static final String[][] FOCUS_MODES = {
        {"مراجعة", "مراجعة", "15"}, {"هادئ", "هادئ", "25"},
        {"إبداعي", "إبداعي", "40"}, {"عميق", "عميق", "50"}};
    private static final String[][] CARD_SIZES = {
        {"صغير", "صغير", "96"}, {"متوسط", "متوسط", "128"},
        {"كبير", "كبير", "160"}, {"واسع", "واسع", "192"}};
    private static final String[][] CORNER_STYLES = {
        {"ناعمة", "ناعمة", "8"}, {"متوازنة", "متوازنة", "16"},
        {"كبيرة", "كبيرة", "24"}, {"دائرية", "دائرية", "32"}};
    private static final String[][] DENSITIES = {
        {"مدمجة", "مدمجة", "8"}, {"متوازنة", "متوازنة", "12"},
        {"مريحة", "مريحة", "16"}};
    private static final String[][] MOODS = {
        {"متعب", "متعب", "2"}, {"قلق", "قلق", "3"},
        {"هادئ", "هادئ", "4"}, {"سعيد", "سعيد", "5"},
        {"متحمس", "متحمس", "5"}};

    private static int dp(Context c, float v) { return SahlUI.dp(c, v); }
    private static String text(Object v) { return SahlRT.text(v); }
    private static double num(Object v) {
        if (v instanceof Number) return SahlRT.num(v);
        if (v instanceof Boolean) return (Boolean) v ? 1 : 0;
        try { return Double.parseDouble(text(v).trim()); }
        catch (Exception e) { return 0; }
    }
    private static Object norm(double v) {
        return v == Math.floor(v) && Math.abs(v) < 9e15
                ? (Object) (long) v : (Object) v;
    }
    private static Object round1(double v) {
        return norm(Math.floor(v * 10 + 0.5) / 10);
    }
    private static Object clamp(Object value, double lo, double hi) {
        if (lo > hi) { double t = lo; lo = hi; hi = t; }
        return norm(Math.max(lo, Math.min(hi, num(value))));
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
            if (kind.equals(m.get("__uis"))) return m;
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
    private static LinearLayout card(ViewGroup parent, boolean glass) {
        Context c = parent.getContext();
        LinearLayout box = new LinearLayout(c);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(dp(c, 16), dp(c, 14), dp(c, 16), dp(c, 16));
        if (glass) {
            GradientDrawable g = new GradientDrawable(
                    GradientDrawable.Orientation.TL_BR,
                    new int[]{0xD9E3EFE9, 0xCCFFFFFF, 0xD9E3EFE9});
            g.setCornerRadius(dp(c, SahlUI.GLASS_RADIUS));
            g.setStroke(dp(c, 1), 0xAA256B57);
            box.setBackground(g);
            SahlUI.softShadow(box, SahlUI.ELEVATION_HIGH);
        } else {
            box.setBackground(bg(c, SahlUI.SURFACE, SahlUI.RADIUS));
            SahlUI.softShadow(box, SahlUI.ELEVATION);
        }
        parent.addView(box, SahlUI.lp(parent, 10));
        SahlUI.enter(box, parent.getChildCount());
        return box;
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
        b.setPadding(dp(c, 16), dp(c, 8), dp(c, 16), dp(c, 8));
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
    private static Bitmap assetBitmap(String path) {
        Activity a = SahlRT.activity;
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
    private static List<Map<String, Object>> copyMaps(
            List<Map<String, Object>> items) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> m : items) {
            Map<String, Object> copied = new LinkedHashMap<>(m);
            for (String key : new String[]{"قيم", "مستويات"}) {
                Object values = copied.get(key);
                if (values instanceof List)
                    copied.put(key,
                            new ArrayList<>((List<?>) values));
            }
            out.add(copied);
        }
        return out;
    }
    private static void head(LinearLayout box, String iconName,
                             String title) {
        Context c = box.getContext();
        LinearLayout head = row(c);
        head.addView(icon(c, iconName, 20, SahlUI.ACCENT));
        TextView t = label(c, title, 15f, SahlUI.TEXT, true);
        LinearLayout.LayoutParams lp = weight();
        lp.setMarginStart(dp(c, 8));
        head.addView(t, lp);
        box.addView(head, SahlUI.lp(box, 2));
    }
    private static LinearLayout dynamic(LinearLayout box) {
        LinearLayout dyn = new LinearLayout(box.getContext());
        dyn.setOrientation(LinearLayout.VERTICAL);
        box.addView(dyn, SahlUI.lp(box, 4));
        return dyn;
    }
    private static void imageInto(LinearLayout dyn,
                                  Map<String, Object> m) {
        Context c = dyn.getContext();
        Bitmap bitmap = assetBitmap(text(m.get("image")));
        if (bitmap != null) {
            ImageView image = new ImageView(c);
            image.setImageBitmap(bitmap);
            image.setScaleType(ImageView.ScaleType.CENTER_CROP);
            image.setContentDescription(text(m.get("name")));
            dyn.addView(image, new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT, dp(c, 170)));
        }
    }
    private static void progressInto(LinearLayout dyn, double fraction) {
        Context c = dyn.getContext();
        LinearLayout track = new LinearLayout(c);
        track.setOrientation(LinearLayout.HORIZONTAL);
        track.setBackground(bg(c, 0xFFDCEBE2, 999));
        View fill = new View(c);
        fill.setBackground(bg(c, SahlUI.ACCENT, 999));
        float f = (float) Math.max(0, Math.min(1, fraction));
        track.addView(fill, new LinearLayout.LayoutParams(
                0, dp(c, 10), Math.max(0.02f, f)));
        track.addView(new View(c), new LinearLayout.LayoutParams(
                0, dp(c, 10), Math.max(0.02f, 1 - f)));
        dyn.addView(track, SahlUI.lp(dyn, 8));
    }
    private interface PressAction { void press(); }
    private static void actionsInto(LinearLayout dyn, String[] labels,
                                    boolean[] primary,
                                    PressAction[] actions) {
        Context c = dyn.getContext();
        LinearLayout line = row(c);
        for (int i = 0; i < labels.length; i++) {
            TextView button = pill(c, labels[i], primary[i]);
            PressAction action = actions[i];
            button.setOnClickListener(v -> action.press());
            LinearLayout.LayoutParams lp = weight();
            if (i > 0) lp.setMarginStart(dp(c, 8));
            line.addView(button, lp);
        }
        dyn.addView(line, SahlUI.lp(dyn, 8));
    }
    private static void lineInto(LinearLayout dyn, String s) {
        dyn.addView(label(dyn.getContext(), s, 13.5f,
                          SahlUI.TEXT_DIM, false),
                    SahlUI.lp(dyn, 4));
    }

    // ---------------- دوال نقية (مفسر = Java بالحرف) ----------------
    public static Object hexShare(Object value, Object total) {
        double whole = num(total);
        if (whole <= 0) return 0L;
        return round1(Math.max(0, Math.min(100,
                num(value) / whole * 100)));
    }
    public static Object arcShare(Object strength, Object total) {
        return hexShare(strength, total);
    }
    public static Object pulsePeaks(Object valuesRaw) {
        List<Object> values = listOf(valuesRaw);
        if (values == null || values.size() < 3) return 0L;
        long peaks = 0;
        for (int i = 1; i < values.size() - 1; i++)
            if (num(values.get(i)) > num(values.get(i - 1))
                    && num(values.get(i)) > num(values.get(i + 1)))
                peaks++;
        return peaks;
    }
    public static Object pulseAverage(Object valuesRaw) {
        List<Object> values = listOf(valuesRaw);
        if (values == null || values.isEmpty()) return 0L;
        double total = 0;
        for (Object v : values) total += num(v);
        return round1(total / values.size());
    }
    public static Object timeCellLevel(Object value, Object peak) {
        double top = num(peak);
        if (top <= 0 || num(value) <= 0) return 0L;
        return (long) Math.max(1, Math.min(4,
                Math.ceil(num(value) / top * 4)));
    }
    private static Object lookup(String[][] table, Object code) {
        String wanted = text(code).trim();
        for (String[] row : table)
            if (row[0].equals(wanted))
                return (long) Integer.parseInt(row[2]);
        return 0L;
    }
    public static Object focusMinutes(Object mode) {
        return lookup(FOCUS_MODES, mode);
    }
    public static Object cardHeightDp(Object size) {
        return lookup(CARD_SIZES, size);
    }
    public static Object cornerRadiusDp(Object style) {
        return lookup(CORNER_STYLES, style);
    }
    public static Object densityPaddingDp(Object density) {
        return lookup(DENSITIES, density);
    }
    public static Object normalizeOrderCode(Object value) {
        String raw = text(value).trim().replace(" ", "");
        java.util.regex.Matcher m = java.util.regex.Pattern
                .compile("([A-Za-z]{2})-?(\\d{4})").matcher(raw);
        if (!m.matches()) return "";
        return m.group(1).toUpperCase() + "-" + m.group(2);
    }
    public static Object isValidOrderCode(Object value) {
        return !text(normalizeOrderCode(value)).isEmpty();
    }
    public static Object orderCodePrefix(Object value) {
        String clean = text(normalizeOrderCode(value));
        return clean.isEmpty() ? "" : clean.substring(0, 2);
    }
    public static Object normalizeFilePath(Object value) {
        String raw = text(value).trim().replace("\\", "/");
        if (raw.isEmpty() || raw.matches("^[A-Za-z]:.*")) return "";
        List<String> parts = new ArrayList<>();
        for (String part : raw.split("/")) {
            if (part.isEmpty() || part.equals(".")) continue;
            if (part.equals("..")) return "";
            parts.add(part);
        }
        return String.join("/", parts);
    }
    public static Object filePathName(Object value) {
        String clean = text(normalizeFilePath(value));
        if (clean.isEmpty()) return "";
        int slash = clean.lastIndexOf('/');
        return slash < 0 ? clean : clean.substring(slash + 1);
    }
    public static Object filePathExtension(Object value) {
        String name = text(filePathName(value));
        if (!name.contains(".")
                || (name.startsWith(".")
                    && name.indexOf('.') == name.lastIndexOf('.')))
            return "";
        return name.substring(name.lastIndexOf('.') + 1).toLowerCase();
    }
    public static Object metroTripsAffordable(Object balance) {
        return metroTripsAffordable(balance, 8L);
    }
    public static Object metroTripsAffordable(Object balance,
                                              Object fare) {
        double price = num(fare);
        if (price <= 0) return 0L;
        return (long) Math.floor(Math.max(0, num(balance)) / price);
    }
    public static Object stadiumFillPercent(Object players,
                                            Object capacity) {
        double cap = num(capacity);
        if (cap <= 0) return 0L;
        return round1(Math.max(0, Math.min(100,
                num(players) / cap * 100)));
    }
    public static Object bikeServiceDue(Object kilometers,
                                        Object limit) {
        double cap = num(limit);
        return cap > 0 && num(kilometers) >= cap;
    }
    public static Object musicLessonRemaining(Object minutes,
                                              Object progress) {
        double done = Math.max(0, Math.min(100, num(progress)));
        return round1(Math.max(0, num(minutes)) * (100 - done) / 100);
    }
    public static Object coffeeTotal(Object price, Object quantity) {
        return coffeeTotal(price, quantity, false);
    }
    public static Object coffeeTotal(Object price, Object quantity,
                                     Object sugar) {
        double qty = Math.max(0, num(quantity));
        double extra = Boolean.TRUE.equals(sugar)
                || "صح".equals(text(sugar)) ? 2 : 0;
        return round1((Math.max(0, num(price)) + extra) * qty);
    }
    public static Object seatRow(Object seat) {
        java.util.regex.Matcher m = java.util.regex.Pattern
                .compile("([A-Za-z])(\\d{1,2})")
                .matcher(text(seat).trim());
        return m.matches() ? m.group(1).toUpperCase() : "";
    }
    public static Object moodScore(Object mood) {
        return lookup(MOODS, mood);
    }
    public static Object routinePercent(Object done, Object total) {
        double whole = num(total);
        if (whole <= 0) return 0L;
        return round1(Math.max(0, Math.min(100,
                num(done) / whole * 100)));
    }
    public static Object waterPercent(Object current, Object goal) {
        return routinePercent(current, goal);
    }
    public static Object focusSessionPercent(Object done,
                                             Object goal) {
        return routinePercent(done, goal);
    }
    private static long timeMinutes(Object value) {
        String t = text(value).trim();
        if (!t.matches("\\d{1,2}:\\d{2}")) return -1;
        String[] parts = t.split(":");
        int hours = Integer.parseInt(parts[0]);
        int minutes = Integer.parseInt(parts[1]);
        if (hours > 23 || minutes > 59) return -1;
        return hours * 60L + minutes;
    }
    public static Object androidYComponents() {
        return new ArrayList<>(Arrays.asList(
                "رسم_سداسيات_كثافة", "رسم_أقواس_ارتباط",
                "رسم_منحنى_نبض", "رسم_مصفوفة_أوقات",
                "منتقي_وضع_تركيز", "منتقي_حجم_بطاقة",
                "منتقي_استدارة_زوايا", "منتقي_كثافة_واجهة",
                "حقل_رقم_طلب", "حقل_مسار_ملف",
                "بطاقة_اشتراك_مترو", "بطاقة_حجز_ملعب",
                "بطاقة_صيانة_دراجة", "بطاقة_درس_موسيقى",
                "بطاقة_طلب_قهوة", "بطاقة_تذكرة_سينما",
                "لوحة_مزاج_يومي", "مخطط_روتين_صباحي",
                "متتبع_شرب_ماء", "لوحة_جلسات_تركيز"));
    }

    // ---------------- تحقق مدخلات ----------------
    private static List<Object> items(Object value, int lo, int hi,
                                      String label) {
        List<Object> raw = listOf(value);
        if (raw == null || raw.size() < lo || raw.size() > hi)
            throw new RuntimeException(label + " بياخد من " + lo
                    + " لـ" + hi + " عنصراً");
        return raw;
    }
    private static List<Map<String, Object>> validateHex(Object v) {
        List<Map<String, Object>> out = new ArrayList<>();
        List<String> titles = new ArrayList<>();
        double total = 0;
        for (Object item : items(v, 3, 18, "رسم_سداسيات_كثافة")) {
            String title;
            double amount;
            Map<String, Object> m = mapOf(item);
            List<Object> pair = listOf(item);
            if (m != null) {
                title = text(getAny(m, "عنوان", "title"));
                amount = num(getAny(m, "قيمة", "value"));
            } else if (pair != null && pair.size() >= 2) {
                title = text(pair.get(0));
                amount = num(pair.get(1));
            } else {
                throw new RuntimeException(
                        "عنصر رسم_سداسيات_كثافة لازم {عنوان، قيمة}");
            }
            if (title.isEmpty() || titles.contains(title))
                throw new RuntimeException(
                        "عنصر رسم_سداسيات_كثافة من غير عنوان أو مكرر");
            if (amount < 0)
                throw new RuntimeException(
                        "قيم رسم_سداسيات_كثافة ماينفعش تكون سالبة");
            titles.add(title);
            total += amount;
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("عنوان", title);
            o.put("قيمة", norm(amount));
            out.add(o);
        }
        for (Map<String, Object> o : out)
            o.put("حصة", hexShare(o.get("قيمة"), total));
        return out;
    }
    private static List<Map<String, Object>> validateArcs(Object v) {
        List<Map<String, Object>> out = new ArrayList<>();
        double total = 0;
        for (Object item : items(v, 2, 12, "رسم_أقواس_ارتباط")) {
            String src, dst;
            double strength;
            Map<String, Object> m = mapOf(item);
            List<Object> pair = listOf(item);
            if (m != null) {
                src = text(getAny(m, "من", "from"));
                dst = text(getAny(m, "إلى", "to"));
                strength = num(getAny(m, "قوة", "strength"));
            } else if (pair != null && pair.size() >= 3) {
                src = text(pair.get(0));
                dst = text(pair.get(1));
                strength = num(pair.get(2));
            } else {
                throw new RuntimeException(
                        "عنصر رسم_أقواس_ارتباط لازم {من، إلى، قوة}");
            }
            if (src.isEmpty() || dst.isEmpty() || src.equals(dst))
                throw new RuntimeException(
                        "قوس الارتباط محتاج طرفين مختلفين");
            if (strength <= 0)
                throw new RuntimeException(
                        "قوة قوس الارتباط لازم تكون موجبة");
            total += strength;
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("من", src);
            o.put("إلى", dst);
            o.put("قوة", norm(strength));
            out.add(o);
        }
        for (Map<String, Object> o : out)
            o.put("حصة", arcShare(o.get("قوة"), total));
        return out;
    }
    private static Map<String, Object> validatePulse(Object v) {
        List<Object> raw = items(v, 5, 60, "رسم_منحنى_نبض");
        List<Object> values = new ArrayList<>();
        double lo = Double.POSITIVE_INFINITY;
        double hi = Double.NEGATIVE_INFINITY;
        for (Object entry : raw) {
            double amount = num(entry);
            values.add(norm(amount));
            lo = Math.min(lo, amount);
            hi = Math.max(hi, amount);
        }
        Map<String, Object> o = new LinkedHashMap<>();
        o.put("قيم", values);
        o.put("أدنى", norm(lo));
        o.put("أعلى", norm(hi));
        o.put("متوسط", pulseAverage(values));
        o.put("قمم", pulsePeaks(values));
        return o;
    }
    private static List<Map<String, Object>> validateTimeMatrix(
            Object v) {
        List<Map<String, Object>> out = new ArrayList<>();
        List<String> titles = new ArrayList<>();
        for (Object item : items(v, 2, 7, "رسم_مصفوفة_أوقات")) {
            String title;
            Object raw;
            Map<String, Object> m = mapOf(item);
            List<Object> pair = listOf(item);
            if (m != null) {
                title = text(getAny(m, "عنوان", "title"));
                raw = getAny(m, "قيم", "values");
            } else if (pair != null && pair.size() >= 2) {
                title = text(pair.get(0));
                raw = pair.get(1);
            } else {
                throw new RuntimeException(
                        "عنصر رسم_مصفوفة_أوقات لازم {عنوان، قيم}");
            }
            if (title.isEmpty() || titles.contains(title))
                throw new RuntimeException(
                        "عنصر رسم_مصفوفة_أوقات من غير عنوان أو مكرر");
            List<Object> series = listOf(raw);
            if (series == null || series.size() != 7)
                throw new RuntimeException(
                        "صف رسم_مصفوفة_أوقات لازم 7 قيم بالضبط");
            List<Object> values = new ArrayList<>();
            double total = 0, peak = 0;
            int peakIndex = 0;
            for (int i = 0; i < series.size(); i++) {
                double amount = num(series.get(i));
                if (amount < 0)
                    throw new RuntimeException(
                            "قيم رسم_مصفوفة_أوقات ماينفعش تكون سالبة");
                values.add(norm(amount));
                total += amount;
                if (amount > peak) { peak = amount; peakIndex = i; }
            }
            List<Object> levels = new ArrayList<>();
            for (Object amount : values)
                levels.add(timeCellLevel(amount, peak));
            titles.add(title);
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("عنوان", title);
            o.put("قيم", values);
            o.put("مجموع", norm(total));
            o.put("متوسط", round1(total / 7));
            o.put("ذروة", (long) peakIndex);
            o.put("مستويات", levels);
            out.add(o);
        }
        return out;
    }

    // ---------------- رسوم Canvas ----------------
    private static final class ChartYView extends View {
        private final Map<String, Object> m;
        private final String kind;
        ChartYView(Context c, Map<String, Object> state, String kind) {
            super(c);
            this.m = state;
            this.kind = kind;
            setContentDescription(kind);
        }
        @Override protected void onMeasure(int w, int h) {
            int width = MeasureSpec.getSize(w);
            if (width <= 0) width = dp(getContext(), 320);
            setMeasuredDimension(width, dp(getContext(), 230));
        }
        @SuppressWarnings("unchecked")
        @Override protected void onDraw(Canvas canvas) {
            super.onDraw(canvas);
            Context c = getContext();
            Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
            float pad = dp(c, 14), w = getWidth() - pad * 2;
            float top = dp(c, 16), bottom = getHeight() - dp(c, 30);
            float height = Math.max(1, bottom - top);
            if ("نبض".equals(kind)) {
                Map<String, Object> summary =
                        (Map<String, Object>) m.get("value");
                if (summary == null) return;
                List<Object> values =
                        (List<Object>) summary.get("قيم");
                double lo = num(summary.get("أدنى"));
                double hi = num(summary.get("أعلى"));
                if (hi == lo) hi = lo + 1;
                Path fill = new Path();
                Path line = new Path();
                for (int i = 0; i < values.size(); i++) {
                    float x = pad + w * i
                            / Math.max(1, values.size() - 1);
                    float y = bottom - (float) (height
                            * (num(values.get(i)) - lo) / (hi - lo));
                    if (i == 0) { line.moveTo(x, y); fill.moveTo(x, bottom); fill.lineTo(x, y); }
                    else { line.lineTo(x, y); fill.lineTo(x, y); }
                    if (i == values.size() - 1) {
                        fill.lineTo(x, bottom);
                        fill.close();
                    }
                }
                p.setStyle(Paint.Style.FILL);
                p.setColor(0x33256B57);
                canvas.drawPath(fill, p);
                p.setStyle(Paint.Style.STROKE);
                p.setStrokeWidth(dp(c, 3));
                p.setStrokeJoin(Paint.Join.ROUND);
                p.setStrokeCap(Paint.Cap.ROUND);
                p.setColor(PALETTE[0]);
                canvas.drawPath(line, p);
                p.setStyle(Paint.Style.FILL);
                p.setColor(SahlUI.TEXT);
                p.setTextSize(dp(c, 12));
                p.setTextAlign(Paint.Align.RIGHT);
                canvas.drawText("متوسط " + text(summary.get("متوسط"))
                        + " · قمم " + text(summary.get("قمم")),
                        pad + w, top + dp(c, 4), p);
                return;
            }
            List<Map<String, Object>> rows =
                    (List<Map<String, Object>>) m.get("value");
            if (rows == null || rows.isEmpty()) return;
            if ("سداسيات".equals(kind)) {
                double peak = 0;
                for (Map<String, Object> r : rows)
                    peak = Math.max(peak, num(r.get("قيمة")));
                if (peak == 0) peak = 1;
                int cols = (int) Math.ceil(Math.sqrt(rows.size() * 1.6));
                int lines = (int) Math.ceil(
                        (double) rows.size() / cols);
                float cellW = w / cols;
                float cellH = height / Math.max(1, lines);
                float radius = Math.min(cellW, cellH) * 0.42f;
                for (int i = 0; i < rows.size(); i++) {
                    Map<String, Object> r = rows.get(i);
                    int col = i % cols, lineIndex = i / cols;
                    float cx = pad + cellW * (col + 0.5f)
                            + (lineIndex % 2 == 1 ? cellW * 0.18f : 0);
                    float cy = top + cellH * (lineIndex + 0.5f);
                    float scale = 0.45f + 0.55f
                            * (float) (num(r.get("قيمة")) / peak);
                    Path hex = new Path();
                    for (int k = 0; k < 6; k++) {
                        double angle = Math.PI / 3 * k + Math.PI / 6;
                        float x = cx + (float) (radius * scale
                                * Math.cos(angle));
                        float y = cy + (float) (radius * scale
                                * Math.sin(angle));
                        if (k == 0) hex.moveTo(x, y);
                        else hex.lineTo(x, y);
                    }
                    hex.close();
                    int color = PALETTE[i % PALETTE.length];
                    p.setStyle(Paint.Style.FILL);
                    p.setColor((color & 0x00FFFFFF) | 0xCC000000);
                    canvas.drawPath(hex, p);
                    p.setColor(0xFFFFFFFF);
                    p.setTextSize(dp(c, 10.5f));
                    p.setTextAlign(Paint.Align.CENTER);
                    canvas.drawText(text(r.get("قيمة")), cx,
                            cy + dp(c, 4), p);
                    p.setColor(SahlUI.TEXT_DIM);
                    p.setTextSize(dp(c, 9.5f));
                    canvas.drawText(text(r.get("عنوان")), cx,
                            cy + radius + dp(c, 11), p);
                }
            } else if ("أقواس".equals(kind)) {
                List<String> nodes = new ArrayList<>();
                double peak = 0;
                for (Map<String, Object> r : rows) {
                    if (!nodes.contains(text(r.get("من"))))
                        nodes.add(text(r.get("من")));
                    if (!nodes.contains(text(r.get("إلى"))))
                        nodes.add(text(r.get("إلى")));
                    peak = Math.max(peak, num(r.get("قوة")));
                }
                if (peak == 0) peak = 1;
                float base = bottom - dp(c, 18);
                float slot = w / Math.max(1, nodes.size() - 1);
                for (int i = 0; i < rows.size(); i++) {
                    Map<String, Object> r = rows.get(i);
                    float x1 = pad + slot * nodes.indexOf(text(r.get("من")));
                    float x2 = pad + slot * nodes.indexOf(text(r.get("إلى")));
                    float arcH = (float) (height * 0.25
                            + height * 0.6 * num(r.get("قوة")) / peak);
                    Path arc = new Path();
                    arc.moveTo(x1, base);
                    arc.quadTo((x1 + x2) / 2, base - arcH * 2, x2, base);
                    p.setStyle(Paint.Style.STROKE);
                    p.setStrokeWidth(dp(c, 2)
                            + (float) (dp(c, 5) * num(r.get("قوة")) / peak));
                    p.setStrokeCap(Paint.Cap.ROUND);
                    p.setColor(PALETTE[i % PALETTE.length]);
                    canvas.drawPath(arc, p);
                }
                p.setStyle(Paint.Style.FILL);
                for (int i = 0; i < nodes.size(); i++) {
                    float x = pad + slot * i;
                    p.setColor(PALETTE[i % PALETTE.length]);
                    canvas.drawCircle(x, base, dp(c, 7), p);
                    p.setColor(SahlUI.TEXT);
                    p.setTextSize(dp(c, 11));
                    p.setTextAlign(Paint.Align.CENTER);
                    canvas.drawText(nodes.get(i), x,
                            base + dp(c, 22), p);
                }
            } else {
                String[] days = {"سبت", "أحد", "اثنين", "ثلاثاء",
                                 "أربعاء", "خميس", "جمعة"};
                float labelW = dp(c, 62);
                float cellW = (w - labelW) / 7;
                float cellH = height / rows.size();
                p.setStyle(Paint.Style.FILL);
                p.setTextSize(dp(c, 10));
                for (int d = 0; d < 7; d++) {
                    p.setColor(SahlUI.TEXT_DIM);
                    p.setTextAlign(Paint.Align.CENTER);
                    canvas.drawText(days[d],
                            pad + labelW + cellW * (d + 0.5f),
                            top + dp(c, 2), p);
                }
                for (int i = 0; i < rows.size(); i++) {
                    Map<String, Object> r = rows.get(i);
                    float y = top + dp(c, 8) + i * cellH;
                    p.setColor(SahlUI.TEXT);
                    p.setTextSize(dp(c, 11));
                    p.setTextAlign(Paint.Align.RIGHT);
                    canvas.drawText(text(r.get("عنوان")),
                            pad + labelW - dp(c, 8),
                            y + cellH / 2 + dp(c, 4), p);
                    List<Object> levels =
                            (List<Object>) r.get("مستويات");
                    List<Object> values =
                            (List<Object>) r.get("قيم");
                    for (int d = 0; d < 7; d++) {
                        int level = (int) num(levels.get(d));
                        int[] shades = {0xFFE7F0EA, 0xFFBFDCCB,
                                        0xFF7FB894, 0xFF4E8A74,
                                        0xFF256B57};
                        p.setColor(shades[Math.min(4, level)]);
                        float x = pad + labelW + d * cellW;
                        canvas.drawRoundRect(new RectF(
                                x + dp(c, 2), y + dp(c, 3),
                                x + cellW - dp(c, 2),
                                y + cellH - dp(c, 5)),
                                dp(c, 7), dp(c, 7), p);
                        p.setColor(level >= 3
                                ? 0xFFFFFFFF : SahlUI.TEXT);
                        p.setTextSize(dp(c, 10));
                        p.setTextAlign(Paint.Align.CENTER);
                        canvas.drawText(text(values.get(d)),
                                x + cellW / 2,
                                y + cellH / 2 + dp(c, 4), p);
                    }
                }
            }
        }
    }
    private static Object chartShell(ViewGroup parent,
                                     Map<String, Object> m,
                                     String drawKind, String title) {
        LinearLayout box = card(parent, false);
        box.setTag(m);
        head(box, "apps", title);
        ChartYView view = new ChartYView(parent.getContext(), m,
                                         drawKind);
        view.setContentDescription(title);
        box.addView(view, SahlUI.lp(box, 8));
        m.put("__redraw", (Runnable) view::invalidate);
        return box;
    }
    private interface RowsValidator {
        List<Map<String, Object>> validate(Object v);
    }
    private static Object rowsChart(ViewGroup parent, Object[] args,
                                    String kind, String drawKind,
                                    String title,
                                    RowsValidator validator) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, kind);
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("__uis", kind);
        m.put("value", validator.validate(a[0]));
        m.put("__cb", cb[0]);
        return chartShell(parent, m, drawKind, title);
    }
    @SuppressWarnings("unchecked")
    private static Object rowsValue(Object view, String kind,
                                    String name) {
        return copyMaps((List<Map<String, Object>>) handle(
                view, kind, name).get("value"));
    }
    private static Object rowsUpdate(Object view, Object value,
                                     String kind, String name,
                                     RowsValidator validator) {
        Map<String, Object> m = handle(view, kind, name);
        m.put("value", validator.validate(value));
        redraw(m);
        Object out = rowsValue(view, kind, name);
        fire(m, out);
        return out;
    }
    @SuppressWarnings("unchecked")
    private static Object rowsBest(Object view, String kind,
                                   String name, String key) {
        List<Map<String, Object>> rows =
                (List<Map<String, Object>>) handle(view, kind, name)
                        .get("value");
        Map<String, Object> best = null;
        for (Map<String, Object> r : rows)
            if (best == null || num(r.get(key)) > num(best.get(key)))
                best = r;
        return copyMaps(Arrays.asList(best)).get(0);
    }
    public static Object hexDensity(ViewGroup parent, Object... args) {
        return rowsChart(parent, args, "رسم_سداسيات_كثافة", "سداسيات",
                "رسم سداسيات كثافة", SahlWaveY::validateHex);
    }
    public static Object hexValue(Object view) {
        return rowsValue(view, "رسم_سداسيات_كثافة", "قيمة_سداسيات");
    }
    public static Object updateHex(Object view, Object value) {
        return rowsUpdate(view, value, "رسم_سداسيات_كثافة",
                "حدث_سداسيات", SahlWaveY::validateHex);
    }
    public static Object hexStrongest(Object view) {
        return rowsBest(view, "رسم_سداسيات_كثافة",
                        "أقوى_خلية_سداسية", "قيمة");
    }
    public static Object arcLinks(ViewGroup parent, Object... args) {
        return rowsChart(parent, args, "رسم_أقواس_ارتباط", "أقواس",
                "رسم أقواس ارتباط", SahlWaveY::validateArcs);
    }
    public static Object arcsValue(Object view) {
        return rowsValue(view, "رسم_أقواس_ارتباط", "قيمة_أقواس");
    }
    public static Object updateArcs(Object view, Object value) {
        return rowsUpdate(view, value, "رسم_أقواس_ارتباط",
                "حدث_أقواس", SahlWaveY::validateArcs);
    }
    public static Object arcsStrongest(Object view) {
        return rowsBest(view, "رسم_أقواس_ارتباط",
                        "أقوى_قوس_ارتباط", "قوة");
    }
    public static Object pulseCurve(ViewGroup parent, Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "رسم_منحنى_نبض");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("__uis", "رسم_منحنى_نبض");
        m.put("value", validatePulse(a[0]));
        m.put("__cb", cb[0]);
        return chartShell(parent, m, "نبض", "رسم منحنى نبض");
    }
    @SuppressWarnings("unchecked")
    public static Object pulseValue(Object view) {
        Map<String, Object> value = (Map<String, Object>) handle(
                view, "رسم_منحنى_نبض", "قيمة_نبض").get("value");
        Map<String, Object> out = new LinkedHashMap<>(value);
        out.put("قيم", new ArrayList<>(
                (List<Object>) value.get("قيم")));
        return out;
    }
    public static Object updatePulse(Object view, Object value) {
        Map<String, Object> m = handle(view, "رسم_منحنى_نبض",
                                       "حدث_نبض");
        m.put("value", validatePulse(value));
        redraw(m);
        Object out = pulseValue(view);
        fire(m, out);
        return out;
    }
    public static Object pulseChartPeaks(Object view) {
        return ((Map<?, ?>) pulseValue(view)).get("قمم");
    }
    public static Object timeMatrix(ViewGroup parent, Object... args) {
        return rowsChart(parent, args, "رسم_مصفوفة_أوقات", "أوقات",
                "رسم مصفوفة أوقات", SahlWaveY::validateTimeMatrix);
    }
    public static Object timeMatrixValue(Object view) {
        return rowsValue(view, "رسم_مصفوفة_أوقات",
                         "قيمة_مصفوفة_أوقات");
    }
    public static Object updateTimeMatrix(Object view, Object value) {
        return rowsUpdate(view, value, "رسم_مصفوفة_أوقات",
                "حدث_مصفوفة_أوقات", SahlWaveY::validateTimeMatrix);
    }
    public static Object timeMatrixBusiest(Object view) {
        return rowsBest(view, "رسم_مصفوفة_أوقات",
                        "أنشط_صف_أوقات", "مجموع");
    }

    // ---------------- منتقيات وحقول ----------------
    private interface ChipAction { void press(String code); }
    private static void chips(LinearLayout box, String[][] options,
                              String selected, int perRow,
                              ChipAction action) {
        Context c = box.getContext();
        LinearLayout current = null;
        for (int i = 0; i < options.length; i++) {
            if (i % perRow == 0) {
                current = row(c);
                box.addView(current, SahlUI.lp(box, 6));
            }
            String code = options[i][0];
            String title = options[i][1];
            TextView chip = pill(c, title, code.equals(selected));
            chip.setContentDescription(title + " " + code);
            LinearLayout.LayoutParams lp = weight();
            lp.setMarginEnd(dp(c, 6));
            chip.setOnClickListener(v -> action.press(code));
            current.addView(chip, lp);
        }
    }
    private static List<String> codesOf(String[][] options) {
        List<String> out = new ArrayList<>();
        for (String[] option : options) out.add(option[0]);
        return out;
    }
    private static Object picker(ViewGroup parent, Object[] args,
                                 String kind, String[][] options,
                                 String fallback, String iconName,
                                 String label, int perRow) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, kind);
        String value = a.length > 1 ? text(a[1]) : fallback;
        if (!codesOf(options).contains(value))
            throw new RuntimeException(kind + " " + label
                    + " «" + value + "»");
        LinearLayout box = card(parent, false);
        Map<String, Object> m = state(box);
        m.put("__uis", kind);
        m.put("title", text(a[0]));
        m.put("value", value);
        m.put("__cb", cb[0]);
        head(box, iconName, text(a[0]));
        LinearLayout dyn = dynamic(box);
        m.put("__redraw", (Runnable) () -> {
            dyn.removeAllViews();
            chips(dyn, options, text(m.get("value")), perRow,
                    code -> setValue(m, "value", code));
        });
        redraw(m);
        return box;
    }
    private static Object pickerSet(Object view, Object value,
                                    String kind, String[][] options,
                                    String name, String label) {
        Map<String, Object> m = handle(view, kind, name);
        List<String> codes = codesOf(options);
        if (value instanceof String && !codes.contains(text(value))
                && !text(value).trim().matches("-?\\d+"))
            throw new RuntimeException(name + " " + label
                    + " «" + text(value) + "»");
        String next = codes.get(indexOf(codes, value, label));
        setValue(m, "value", next);
        return next;
    }
    public static Object focusModePicker(ViewGroup parent,
                                         Object... args) {
        return picker(parent, args, "منتقي_وضع_تركيز", FOCUS_MODES,
                "هادئ", "bolt", "وضع تركيز مش معروف", 4);
    }
    public static Object focusModeValue(Object view) {
        return handle(view, "منتقي_وضع_تركيز",
                      "قيمة_وضع_تركيز").get("value");
    }
    public static Object setFocusMode(Object view, Object value) {
        return pickerSet(view, value, "منتقي_وضع_تركيز", FOCUS_MODES,
                "عين_وضع_تركيز", "وضع تركيز مش معروف");
    }
    public static Object focusPickerMinutes(Object view) {
        return focusMinutes(focusModeValue(view));
    }
    public static Object cardSizePicker(ViewGroup parent,
                                        Object... args) {
        return picker(parent, args, "منتقي_حجم_بطاقة", CARD_SIZES,
                "متوسط", "apps", "حجم بطاقة مش معروف", 4);
    }
    public static Object cardSizeValue(Object view) {
        return handle(view, "منتقي_حجم_بطاقة",
                      "قيمة_حجم_بطاقة").get("value");
    }
    public static Object setCardSize(Object view, Object value) {
        return pickerSet(view, value, "منتقي_حجم_بطاقة", CARD_SIZES,
                "عين_حجم_بطاقة", "حجم بطاقة مش معروف");
    }
    public static Object cardPickerHeight(Object view) {
        return cardHeightDp(cardSizeValue(view));
    }
    public static Object cornerPicker(ViewGroup parent,
                                      Object... args) {
        return picker(parent, args, "منتقي_استدارة_زوايا",
                CORNER_STYLES, "متوازنة", "palette",
                "استدارة زوايا مش معروفة", 4);
    }
    public static Object cornerValue(Object view) {
        return handle(view, "منتقي_استدارة_زوايا",
                      "قيمة_استدارة_زوايا").get("value");
    }
    public static Object setCorner(Object view, Object value) {
        return pickerSet(view, value, "منتقي_استدارة_زوايا",
                CORNER_STYLES, "عين_استدارة_زوايا",
                "استدارة زوايا مش معروفة");
    }
    public static Object cornerPickerRadius(Object view) {
        return cornerRadiusDp(cornerValue(view));
    }
    public static Object densityPicker(ViewGroup parent,
                                       Object... args) {
        return picker(parent, args, "منتقي_كثافة_واجهة", DENSITIES,
                "متوازنة", "tune", "كثافة واجهة مش معروفة", 3);
    }
    public static Object uiDensityValue(Object view) {
        return handle(view, "منتقي_كثافة_واجهة",
                      "قيمة_كثافة_واجهة").get("value");
    }
    public static Object setUiDensity(Object view, Object value) {
        return pickerSet(view, value, "منتقي_كثافة_واجهة", DENSITIES,
                "عين_كثافة_واجهة", "كثافة واجهة مش معروفة");
    }
    public static Object uiDensityPickerPadding(Object view) {
        return densityPaddingDp(uiDensityValue(view));
    }

    private interface Normalizer { String normalize(String raw); }
    private static EditText field(Context c, String hint,
                                  String description) {
        EditText field = new EditText(c);
        field.setHint(hint);
        field.setSingleLine(true);
        field.setInputType(InputType.TYPE_CLASS_TEXT);
        field.setTextSize(15f * SahlUI.FONT_SCALE);
        field.setTextColor(SahlUI.TEXT);
        field.setTypeface(SahlUI.font(false));
        field.setPadding(dp(c, 14), dp(c, 10), dp(c, 14), dp(c, 10));
        field.setBackground(bg(c, SahlUI.SURFACE_HIGH, 16));
        field.setContentDescription(description);
        return field;
    }
    private static Object textInput(ViewGroup parent, Object[] args,
                                    String kind, String iconName,
                                    String hint, String error,
                                    Normalizer normalizer) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, kind);
        String raw = a.length > 1 ? text(a[1]) : "";
        String value = raw.isEmpty() ? "" : normalizer.normalize(raw);
        if (!raw.isEmpty() && value.isEmpty())
            throw new RuntimeException(
                    kind + " " + error + " «" + raw + "»");
        LinearLayout box = card(parent, false);
        Map<String, Object> m = state(box);
        m.put("__uis", kind);
        m.put("title", text(a[0]));
        m.put("value", value);
        m.put("__cb", cb[0]);
        head(box, iconName, text(a[0]));
        EditText input = field(parent.getContext(), hint, text(a[0]));
        input.setText(value);
        box.addView(input, SahlUI.lp(box, 8));
        TextView status = label(parent.getContext(),
                value.isEmpty() ? "لسه فاضي" : value, 12.5f,
                SahlUI.TEXT_DIM, false);
        box.addView(status, SahlUI.lp(box, 4));
        m.put("__input", input);
        m.put("__status", status);
        input.addTextChangedListener(new TextWatcher() {
            @Override public void beforeTextChanged(
                    CharSequence s, int start, int count, int after) {}
            @Override public void onTextChanged(
                    CharSequence s, int start, int before, int count) {}
            @Override public void afterTextChanged(Editable s) {
                String typed = s.toString().trim();
                String clean = typed.isEmpty()
                        ? "" : normalizer.normalize(typed);
                if (!typed.isEmpty() && clean.isEmpty()) {
                    status.setText(error);
                    return;
                }
                status.setText(clean.isEmpty() ? "لسه فاضي" : clean);
                Object old = m.get("value");
                if (!clean.equals(old)) {
                    m.put("value", clean);
                    fire(m, clean);
                }
            }
        });
        return box;
    }
    private static Object textInputSet(Object view, Object rawValue,
                                       String kind, String name,
                                       String error,
                                       Normalizer normalizer) {
        Map<String, Object> m = handle(view, kind, name);
        String raw = text(rawValue);
        String value = raw.isEmpty() ? "" : normalizer.normalize(raw);
        if (!raw.isEmpty() && value.isEmpty())
            throw new RuntimeException(
                    name + " " + error + " «" + raw + "»");
        Object old = m.get("value");
        if (!value.equals(old)) {
            m.put("value", value);
            Object input = m.get("__input");
            if (input instanceof EditText)
                ((EditText) input).setText(value);
            Object status = m.get("__status");
            if (status instanceof TextView)
                ((TextView) status).setText(
                        value.isEmpty() ? "لسه فاضي" : value);
            fire(m, value);
        }
        return value;
    }
    public static Object orderCodeInput(ViewGroup parent,
                                        Object... args) {
        return textInput(parent, args, "حقل_رقم_طلب", "search",
                "AB-1234", "رقم طلب مش صالح",
                raw -> text(normalizeOrderCode(raw)));
    }
    public static Object orderCodeValue(Object view) {
        return handle(view, "حقل_رقم_طلب", "قيمة_رقم_طلب").get("value");
    }
    public static Object setOrderCode(Object view, Object value) {
        return textInputSet(view, value, "حقل_رقم_طلب", "عين_رقم_طلب",
                "رقم طلب مش صالح",
                raw -> text(normalizeOrderCode(raw)));
    }
    public static Object orderCodeFieldValid(Object view) {
        return isValidOrderCode(orderCodeValue(view));
    }
    public static Object orderCodeFieldPrefix(Object view) {
        return orderCodePrefix(orderCodeValue(view));
    }
    public static Object filePathInput(ViewGroup parent,
                                       Object... args) {
        return textInput(parent, args, "حقل_مسار_ملف", "folder_open",
                "assets/images/hero.jpg", "مسار مش صالح",
                raw -> text(normalizeFilePath(raw)));
    }
    public static Object filePathValue(Object view) {
        return handle(view, "حقل_مسار_ملف",
                      "قيمة_مسار_ملف").get("value");
    }
    public static Object setFilePath(Object view, Object value) {
        return textInputSet(view, value, "حقل_مسار_ملف",
                "عين_مسار_ملف", "مسار مش صالح",
                raw -> text(normalizeFilePath(raw)));
    }
    public static Object filePathFieldExtension(Object view) {
        return filePathExtension(filePathValue(view));
    }
    public static Object filePathFieldName(Object view) {
        return filePathName(filePathValue(view));
    }

    // ---------------- بطاقات زجاجية ----------------
    private interface CardRenderer {
        void render(LinearLayout dyn, Map<String, Object> m);
    }
    private static Object glassShell(ViewGroup parent,
                                     Map<String, Object> m,
                                     String iconName, String title,
                                     CardRenderer renderer) {
        LinearLayout box = card(parent, true);
        box.setTag(m);
        m.put("__view", box);
        head(box, iconName, title);
        LinearLayout dyn = dynamic(box);
        m.put("__redraw", (Runnable) () -> {
            dyn.removeAllViews();
            renderer.render(dyn, m);
        });
        redraw(m);
        return box;
    }
    private static Map<String, Object> baseState(String kind, Object cb) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("__uis", kind);
        m.put("__cb", cb);
        return m;
    }

    public static Object metroCard(ViewGroup parent, Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 3, 4, "بطاقة_اشتراك_مترو");
        double balance = num(a[1]);
        long trips = (long) num(a[2]);
        if (balance < 0 || trips < 0)
            throw new RuntimeException(
                    "رصيد ورحلات المترو ماينفعش تكون سالبة");
        Map<String, Object> m = baseState("بطاقة_اشتراك_مترو", cb[0]);
        m.put("name", text(a[0]));
        m.put("balance", norm(balance));
        m.put("trips", trips);
        m.put("image", a.length > 3 ? text(a[3]) : "");
        return glassShell(parent, m, "directions_car", text(a[0]),
                (dyn, state) -> {
                    imageInto(dyn, state);
                    Map<String, Object> value = metroMap(state);
                    lineInto(dyn, "رصيد " + text(value.get("رصيد"))
                            + " جنيه · رحلات " + text(value.get("رحلات"))
                            + " · ممكنة بالرصيد "
                            + text(value.get("رحلات_ممكنة")));
                    actionsInto(dyn,
                            new String[]{"استخدم رحلة", "اشحن 50"},
                            new boolean[]{true, false},
                            new PressAction[]{
                                () -> useMetroTrip(parentTag(state)),
                                () -> topUpMetro(parentTag(state), 50L)});
                });
    }
    // الحاوية نفسها هي المقبض: بنخزن مرجعها في الحالة عند الإنشاء
    private static Object parentTag(Map<String, Object> m) {
        return m.get("__view");
    }
    private static Map<String, Object> metroMap(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("رصيد", m.get("balance"));
        out.put("رحلات", m.get("trips"));
        out.put("صورة", m.get("image"));
        out.put("رحلات_ممكنة", metroTripsAffordable(m.get("balance")));
        out.put("أجرة", 8L);
        return out;
    }
    public static Object metroValue(Object view) {
        return metroMap(handle(view, "بطاقة_اشتراك_مترو",
                               "قيمة_اشتراك_مترو"));
    }
    public static Object useMetroTrip(Object view) {
        Map<String, Object> m = handle(view, "بطاقة_اشتراك_مترو",
                                       "استخدم_رحلة_مترو");
        long trips = (long) num(m.get("trips"));
        double balance = num(m.get("balance"));
        if (trips > 0 && balance >= 8) {
            m.put("trips", trips - 1);
            m.put("balance", norm(balance - 8));
            redraw(m);
            fire(m, metroMap(m));
        }
        return metroMap(m);
    }
    public static Object topUpMetro(Object view, Object amount) {
        Map<String, Object> m = handle(view, "بطاقة_اشتراك_مترو",
                                       "اشحن_رصيد_مترو");
        double value = num(amount);
        if (value <= 0)
            throw new RuntimeException(
                    "مبلغ شحن المترو لازم يكون موجباً");
        m.put("balance", norm(num(m.get("balance")) + value));
        redraw(m);
        fire(m, metroMap(m));
        return metroMap(m);
    }

    public static Object stadiumCard(ViewGroup parent, Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 4, 6, "بطاقة_حجز_ملعب");
        if (timeMinutes(a[1]) < 0)
            throw new RuntimeException(
                    "بطاقة_حجز_ملعب وقت بصيغة HH:MM");
        long players = (long) num(a[2]);
        long capacity = (long) num(a[3]);
        if (capacity <= 0 || players < 0 || players > capacity)
            throw new RuntimeException(
                    "لاعبو الملعب من 0 للسعة والسعة موجبة");
        Map<String, Object> m = baseState("بطاقة_حجز_ملعب", cb[0]);
        m.put("name", text(a[0]));
        m.put("time", text(a[1]));
        m.put("players", players);
        m.put("capacity", capacity);
        m.put("image", a.length > 4 ? text(a[4]) : "");
        m.put("confirmed", a.length > 5
                && Boolean.TRUE.equals(a[5]));
        return glassShell(parent, m, "star", text(a[0]),
                (dyn, state) -> {
                    imageInto(dyn, state);
                    Map<String, Object> value = stadiumMap(state);
                    lineInto(dyn, "الوقت " + text(value.get("وقت"))
                            + " · لاعبون " + text(value.get("لاعبون"))
                            + "/" + text(value.get("سعة"))
                            + " · فاضي " + text(value.get("أماكن_فاضية"))
                            + (Boolean.TRUE.equals(value.get("مؤكد"))
                               ? " · مؤكد" : " · غير مؤكد"));
                    progressInto(dyn, num(value.get("امتلاء")) / 100);
                    actionsInto(dyn,
                            new String[]{"ضيف لاعب", "بدل التأكيد"},
                            new boolean[]{true, false},
                            new PressAction[]{
                                () -> addStadiumPlayer(parentTag(state)),
                                () -> toggleStadiumConfirmed(
                                        parentTag(state))});
                });
    }
    private static Map<String, Object> stadiumMap(
            Map<String, Object> m) {
        long players = (long) num(m.get("players"));
        long capacity = (long) num(m.get("capacity"));
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("وقت", m.get("time"));
        out.put("لاعبون", players);
        out.put("سعة", capacity);
        out.put("أماكن_فاضية", capacity - players);
        out.put("امتلاء", stadiumFillPercent(players, capacity));
        out.put("صورة", m.get("image"));
        out.put("مؤكد", m.get("confirmed"));
        return out;
    }
    public static Object stadiumValue(Object view) {
        return stadiumMap(handle(view, "بطاقة_حجز_ملعب",
                                 "قيمة_حجز_ملعب"));
    }
    public static Object toggleStadiumConfirmed(Object view) {
        Map<String, Object> m = handle(view, "بطاقة_حجز_ملعب",
                                       "بدل_تأكيد_ملعب");
        boolean next = !Boolean.TRUE.equals(m.get("confirmed"));
        m.put("confirmed", next);
        redraw(m);
        fire(m, next);
        return next;
    }
    public static Object addStadiumPlayer(Object view) {
        Map<String, Object> m = handle(view, "بطاقة_حجز_ملعب",
                                       "ضيف_لاعب_ملعب");
        long players = (long) num(m.get("players"));
        if (players < (long) num(m.get("capacity"))) {
            m.put("players", players + 1);
            redraw(m);
            fire(m, stadiumMap(m));
        }
        return stadiumMap(m);
    }

    public static Object bikeCard(ViewGroup parent, Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 3, 4, "بطاقة_صيانة_دراجة");
        double km = num(a[1]), limit = num(a[2]);
        if (km < 0 || limit <= 0)
            throw new RuntimeException(
                    "كيلومترات الدراجة مش سالبة وحدها موجب");
        Map<String, Object> m = baseState("بطاقة_صيانة_دراجة", cb[0]);
        m.put("name", text(a[0]));
        m.put("km", norm(km));
        m.put("limit", norm(limit));
        m.put("image", a.length > 3 ? text(a[3]) : "");
        return glassShell(parent, m, "build", text(a[0]),
                (dyn, state) -> {
                    imageInto(dyn, state);
                    Map<String, Object> value = bikeMap(state);
                    lineInto(dyn, text(value.get("كيلومترات"))
                            + " كم من حد " + text(value.get("حد"))
                            + " · باقي " + text(value.get("باقي"))
                            + " · " + text(value.get("حالة")));
                    progressInto(dyn, Math.min(1,
                            num(value.get("كيلومترات"))
                            / Math.max(1, num(value.get("حد")))));
                    actionsInto(dyn,
                            new String[]{"زود 10 كم", "صفر الصيانة"},
                            new boolean[]{true, false},
                            new PressAction[]{
                                () -> addBikeKilometers(
                                        parentTag(state), 10L),
                                () -> resetBikeService(parentTag(state))});
                });
    }
    private static Map<String, Object> bikeMap(Map<String, Object> m) {
        boolean due = Boolean.TRUE.equals(
                bikeServiceDue(m.get("km"), m.get("limit")));
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("كيلومترات", m.get("km"));
        out.put("حد", m.get("limit"));
        out.put("صورة", m.get("image"));
        out.put("باقي", norm(Math.max(0,
                num(m.get("limit")) - num(m.get("km")))));
        out.put("مستحقة", due);
        out.put("حالة", due ? "صيانة مستحقة" : "جاهزة");
        return out;
    }
    public static Object bikeValue(Object view) {
        return bikeMap(handle(view, "بطاقة_صيانة_دراجة",
                              "قيمة_صيانة_دراجة"));
    }
    public static Object addBikeKilometers(Object view, Object amount) {
        Map<String, Object> m = handle(view, "بطاقة_صيانة_دراجة",
                                       "زود_كيلومترات_دراجة");
        double value = num(amount);
        if (value <= 0)
            throw new RuntimeException(
                    "الكيلومترات المضافة لازم تكون موجبة");
        m.put("km", norm(num(m.get("km")) + value));
        redraw(m);
        fire(m, bikeMap(m));
        return bikeMap(m);
    }
    public static Object resetBikeService(Object view) {
        Map<String, Object> m = handle(view, "بطاقة_صيانة_دراجة",
                                       "صفر_صيانة_دراجة");
        if (num(m.get("km")) != 0) {
            m.put("km", 0L);
            redraw(m);
            fire(m, bikeMap(m));
        }
        return bikeMap(m);
    }

    public static Object musicLessonCard(ViewGroup parent,
                                         Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 4, 5, "بطاقة_درس_موسيقى");
        double minutes = num(a[2]);
        if (minutes <= 0)
            throw new RuntimeException(
                    "دقائق درس الموسيقى لازم تكون موجبة");
        Map<String, Object> m = baseState("بطاقة_درس_موسيقى", cb[0]);
        m.put("name", text(a[0]));
        m.put("teacher", text(a[1]));
        m.put("minutes", norm(minutes));
        m.put("progress", clamp(a[3], 0, 100));
        m.put("image", a.length > 4 ? text(a[4]) : "");
        return glassShell(parent, m, "volume_up", text(a[0]),
                (dyn, state) -> {
                    imageInto(dyn, state);
                    Map<String, Object> value = musicMap(state);
                    lineInto(dyn, "مع " + text(value.get("معلم"))
                            + " · تقدم " + text(value.get("تقدم"))
                            + "% · باقي "
                            + text(value.get("باقي_دقائق")) + " دقيقة");
                    progressInto(dyn, num(value.get("تقدم")) / 100);
                    actionsInto(dyn, new String[]{"قدم الدرس"},
                            new boolean[]{true},
                            new PressAction[]{() -> advanceMusicLesson(
                                    parentTag(state))});
                });
    }
    private static Map<String, Object> musicMap(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("معلم", m.get("teacher"));
        out.put("دقائق", m.get("minutes"));
        out.put("تقدم", m.get("progress"));
        out.put("صورة", m.get("image"));
        out.put("باقي_دقائق", musicLessonRemaining(
                m.get("minutes"), m.get("progress")));
        out.put("حالة", num(m.get("progress")) >= 100 ? "خلص" : "جاري");
        return out;
    }
    public static Object musicLessonValue(Object view) {
        return musicMap(handle(view, "بطاقة_درس_موسيقى",
                               "قيمة_درس_موسيقى"));
    }
    public static Object advanceMusicLesson(Object view) {
        Map<String, Object> m = handle(view, "بطاقة_درس_موسيقى",
                                       "قدم_درس_موسيقى");
        if (num(m.get("progress")) < 100) {
            m.put("progress",
                  clamp(num(m.get("progress")) + 10, 0, 100));
            redraw(m);
            fire(m, musicMap(m));
        }
        return musicMap(m);
    }
    public static Object setMusicMinutes(Object view, Object minutes) {
        Map<String, Object> m = handle(view, "بطاقة_درس_موسيقى",
                                       "عين_دقائق_درس");
        double value = num(minutes);
        if (value <= 0)
            throw new RuntimeException(
                    "دقائق درس الموسيقى لازم تكون موجبة");
        if (num(m.get("minutes")) != value) {
            m.put("minutes", norm(value));
            redraw(m);
            fire(m, musicMap(m));
        }
        return musicMap(m);
    }

    public static Object coffeeCard(ViewGroup parent, Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 2, 4, "بطاقة_طلب_قهوة");
        double price = num(a[1]);
        if (price < 0)
            throw new RuntimeException(
                    "سعر القهوة ماينفعش يكون سالباً");
        Map<String, Object> m = baseState("بطاقة_طلب_قهوة", cb[0]);
        m.put("name", text(a[0]));
        m.put("price", norm(price));
        m.put("quantity", a.length > 2
                ? (long) num(clamp(a[2], 1, 20)) : 1L);
        m.put("image", a.length > 3 ? text(a[3]) : "");
        m.put("sugar", false);
        return glassShell(parent, m, "favorite", text(a[0]),
                (dyn, state) -> {
                    imageInto(dyn, state);
                    Map<String, Object> value = coffeeMap(state);
                    lineInto(dyn, "كمية " + text(value.get("كمية"))
                            + " · سعر " + text(value.get("سعر"))
                            + (Boolean.TRUE.equals(value.get("سكر"))
                               ? " · بسكر" : " · من غير سكر")
                            + " · إجمالي " + text(value.get("إجمالي")));
                    actionsInto(dyn,
                            new String[]{"زود كوب", "بدل السكر"},
                            new boolean[]{true, false},
                            new PressAction[]{
                                () -> addCoffeeCup(parentTag(state)),
                                () -> toggleCoffeeSugar(parentTag(state))});
                });
    }
    private static Map<String, Object> coffeeMap(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("سعر", m.get("price"));
        out.put("كمية", m.get("quantity"));
        out.put("صورة", m.get("image"));
        out.put("سكر", m.get("sugar"));
        out.put("إجمالي", coffeeTotal(m.get("price"),
                m.get("quantity"), m.get("sugar")));
        return out;
    }
    public static Object coffeeValue(Object view) {
        return coffeeMap(handle(view, "بطاقة_طلب_قهوة",
                                "قيمة_طلب_قهوة"));
    }
    public static Object addCoffeeCup(Object view) {
        Map<String, Object> m = handle(view, "بطاقة_طلب_قهوة",
                                       "زود_كمية_قهوة");
        long quantity = (long) num(m.get("quantity"));
        if (quantity < 20) {
            m.put("quantity", quantity + 1);
            redraw(m);
            fire(m, coffeeMap(m));
        }
        return coffeeMap(m);
    }
    public static Object toggleCoffeeSugar(Object view) {
        Map<String, Object> m = handle(view, "بطاقة_طلب_قهوة",
                                       "بدل_سكر_قهوة");
        boolean next = !Boolean.TRUE.equals(m.get("sugar"));
        m.put("sugar", next);
        redraw(m);
        fire(m, next);
        return next;
    }

    public static Object cinemaCard(ViewGroup parent, Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 4, 6, "بطاقة_تذكرة_سينما");
        if (timeMinutes(a[1]) < 0)
            throw new RuntimeException(
                    "بطاقة_تذكرة_سينما وقت بصيغة HH:MM");
        if (text(seatRow(a[2])).isEmpty())
            throw new RuntimeException(
                    "بطاقة_تذكرة_سينما مقعد بصيغة حرف ورقم");
        double price = num(a[3]);
        if (price < 0)
            throw new RuntimeException(
                    "سعر تذكرة السينما ماينفعش يكون سالباً");
        Map<String, Object> m = baseState("بطاقة_تذكرة_سينما", cb[0]);
        m.put("name", text(a[0]));
        m.put("time", text(a[1]));
        m.put("seat", text(a[2]).trim().toUpperCase());
        m.put("price", norm(price));
        m.put("image", a.length > 4 ? text(a[4]) : "");
        m.put("reserved", a.length > 5
                && Boolean.TRUE.equals(a[5]));
        return glassShell(parent, m, "play_arrow", text(a[0]),
                (dyn, state) -> {
                    imageInto(dyn, state);
                    Map<String, Object> value = cinemaMap(state);
                    lineInto(dyn, "الوقت " + text(value.get("وقت"))
                            + " · مقعد " + text(value.get("مقعد"))
                            + " · سعر " + text(value.get("سعر"))
                            + (Boolean.TRUE.equals(value.get("محجوزة"))
                               ? " · محجوزة" : " · غير محجوزة"));
                    actionsInto(dyn, new String[]{"بدل الحجز"},
                            new boolean[]{true},
                            new PressAction[]{() -> toggleCinemaReserved(
                                    parentTag(state))});
                });
    }
    private static Map<String, Object> cinemaMap(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("وقت", m.get("time"));
        out.put("مقعد", m.get("seat"));
        out.put("صف", seatRow(m.get("seat")));
        out.put("سعر", m.get("price"));
        out.put("صورة", m.get("image"));
        out.put("محجوزة", m.get("reserved"));
        return out;
    }
    public static Object cinemaValue(Object view) {
        return cinemaMap(handle(view, "بطاقة_تذكرة_سينما",
                                "قيمة_تذكرة_سينما"));
    }
    public static Object toggleCinemaReserved(Object view) {
        Map<String, Object> m = handle(view, "بطاقة_تذكرة_سينما",
                                       "بدل_حجز_سينما");
        boolean next = !Boolean.TRUE.equals(m.get("reserved"));
        m.put("reserved", next);
        redraw(m);
        fire(m, next);
        return next;
    }
    public static Object setCinemaSeat(Object view, Object seat) {
        Map<String, Object> m = handle(view, "بطاقة_تذكرة_سينما",
                                       "عين_مقعد_سينما");
        if (text(seatRow(seat)).isEmpty())
            throw new RuntimeException(
                    "مقعد السينما بصيغة حرف ورقم");
        String next = text(seat).trim().toUpperCase();
        if (!next.equals(m.get("seat"))) {
            m.put("seat", next);
            redraw(m);
            fire(m, cinemaMap(m));
        }
        return cinemaMap(m);
    }

    // ---------------- لوحات تفاعلية ----------------
    public static Object moodBoard(ViewGroup parent, Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "لوحة_مزاج_يومي");
        String value = a.length > 1 ? text(a[1]) : "هادئ";
        if (!codesOf(MOODS).contains(value))
            throw new RuntimeException(
                    "لوحة_مزاج_يومي مزاج مش معروف «" + value + "»");
        LinearLayout box = card(parent, false);
        Map<String, Object> m = state(box);
        m.put("__uis", "لوحة_مزاج_يومي");
        m.put("title", text(a[0]));
        m.put("value", value);
        m.put("__cb", cb[0]);
        m.put("__view", box);
        head(box, "favorite", text(a[0]));
        LinearLayout dyn = dynamic(box);
        m.put("__redraw", (Runnable) () -> {
            dyn.removeAllViews();
            lineInto(dyn, "مزاجك " + text(m.get("value"))
                    + " · نقاط " + text(moodScore(m.get("value"))));
            chips(dyn, MOODS, text(m.get("value")), 3,
                    code -> {
                        if (!code.equals(m.get("value"))) {
                            m.put("value", code);
                            redraw(m);
                            fire(m, moodMap(m));
                        }
                    });
        });
        redraw(m);
        return box;
    }
    private static Map<String, Object> moodMap(Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", m.get("title"));
        out.put("مزاج", m.get("value"));
        out.put("نقاط", moodScore(m.get("value")));
        return out;
    }
    public static Object dailyMoodValue(Object view) {
        return moodMap(handle(view, "لوحة_مزاج_يومي",
                              "قيمة_مزاج_يومي"));
    }
    public static Object setMood(Object view, Object value) {
        Map<String, Object> m = handle(view, "لوحة_مزاج_يومي",
                                       "عين_مزاج_يومي");
        List<String> codes = codesOf(MOODS);
        if (value instanceof String && !codes.contains(text(value))
                && !text(value).trim().matches("-?\\d+"))
            throw new RuntimeException(
                    "عين_مزاج_يومي مزاج مش معروف «" + text(value) + "»");
        String next = codes.get(indexOf(codes, value,
                                        "مزاج مش معروف"));
        if (!next.equals(m.get("value"))) {
            m.put("value", next);
            redraw(m);
            fire(m, moodMap(m));
        }
        return moodMap(m);
    }
    public static Object moodBoardScore(Object view) {
        return ((Map<?, ?>) dailyMoodValue(view)).get("نقاط");
    }

    public static Object morningRoutine(ViewGroup parent,
                                        Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 2, 2, "مخطط_روتين_صباحي");
        List<Object> raw = listOf(a[1]);
        if (raw == null)
            throw new RuntimeException(
                    "مخطط_روتين_صباحي خطواته قائمة نصوص");
        List<String> titles = new ArrayList<>();
        for (Object v : raw) titles.add(text(v));
        if (titles.size() < 3 || titles.size() > 10
                || titles.stream().distinct().count() != titles.size()
                || titles.stream().anyMatch(String::isEmpty))
            throw new RuntimeException(
                    "مخطط_روتين_صباحي من 3 لـ10 خطوات مختلفة");
        LinearLayout box = card(parent, false);
        Map<String, Object> m = state(box);
        m.put("__uis", "مخطط_روتين_صباحي");
        m.put("title", text(a[0]));
        List<Map<String, Object>> steps = new ArrayList<>();
        for (String title : titles) {
            Map<String, Object> step = new LinkedHashMap<>();
            step.put("عنوان", title);
            step.put("تم", false);
            steps.add(step);
        }
        m.put("steps", steps);
        m.put("__cb", cb[0]);
        m.put("__view", box);
        head(box, "schedule", text(a[0]));
        LinearLayout dyn = dynamic(box);
        m.put("__redraw", (Runnable) () -> {
            dyn.removeAllViews();
            Map<String, Object> value = routineMap(m);
            lineInto(dyn, "تم " + text(value.get("تم")) + " من "
                    + text(value.get("كل")) + " · "
                    + text(value.get("نسبة")) + "%");
            progressInto(dyn, num(value.get("نسبة")) / 100);
            for (Map<String, Object> step : steps) {
                boolean done = Boolean.TRUE.equals(step.get("تم"));
                TextView chip = pill(dyn.getContext(),
                        (done ? "تم · " : "") + text(step.get("عنوان")),
                        done);
                chip.setOnClickListener(v -> toggleRoutineStep(
                        box, step.get("عنوان")));
                dyn.addView(chip, SahlUI.lp(dyn, 6));
            }
        });
        redraw(m);
        return box;
    }
    @SuppressWarnings("unchecked")
    private static Map<String, Object> routineMap(
            Map<String, Object> m) {
        List<Map<String, Object>> steps =
                (List<Map<String, Object>>) m.get("steps");
        long done = steps.stream()
                .filter(s -> Boolean.TRUE.equals(s.get("تم"))).count();
        List<Object> copied = new ArrayList<>();
        for (Map<String, Object> s : steps)
            copied.add(new LinkedHashMap<>(s));
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", m.get("title"));
        out.put("خطوات", copied);
        out.put("تم", done);
        out.put("كل", (long) steps.size());
        out.put("نسبة", routinePercent(done, steps.size()));
        return out;
    }
    public static Object routineValue(Object view) {
        return routineMap(handle(view, "مخطط_روتين_صباحي",
                                 "قيمة_روتين_صباحي"));
    }
    @SuppressWarnings("unchecked")
    public static Object toggleRoutineStep(Object view, Object step) {
        Map<String, Object> m = handle(view, "مخطط_روتين_صباحي",
                                       "بدل_خطوة_روتين");
        List<Map<String, Object>> steps =
                (List<Map<String, Object>>) m.get("steps");
        List<String> titles = new ArrayList<>();
        for (Map<String, Object> s : steps)
            titles.add(text(s.get("عنوان")));
        int idx = indexOf(titles, step, "خطوة روتين");
        Map<String, Object> target = steps.get(idx);
        target.put("تم", !Boolean.TRUE.equals(target.get("تم")));
        redraw(m);
        fire(m, routineMap(m));
        return routineMap(m);
    }
    public static Object routineBoardPercent(Object view) {
        return ((Map<?, ?>) routineValue(view)).get("نسبة");
    }

    public static Object waterTracker(ViewGroup parent,
                                      Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "متتبع_شرب_ماء");
        double goal = num(a[0]);
        if (goal <= 0)
            throw new RuntimeException(
                    "هدف شرب الماء لازم يكون موجباً");
        LinearLayout box = card(parent, false);
        Map<String, Object> m = state(box);
        m.put("__uis", "متتبع_شرب_ماء");
        m.put("goal", norm(goal));
        m.put("current", a.length > 1 ? clamp(a[1], 0, goal * 2) : 0L);
        m.put("__cb", cb[0]);
        m.put("__view", box);
        head(box, "favorite", "متتبع شرب ماء");
        LinearLayout dyn = dynamic(box);
        m.put("__redraw", (Runnable) () -> {
            dyn.removeAllViews();
            Map<String, Object> value = waterMap(m);
            lineInto(dyn, text(value.get("حالي_مل")) + " من "
                    + text(value.get("هدف_مل")) + " مل · باقي "
                    + text(value.get("باقي_مل")) + " · "
                    + text(value.get("نسبة")) + "%");
            progressInto(dyn, num(value.get("نسبة")) / 100);
            actionsInto(dyn, new String[]{"اشرب 250 مل", "صفر"},
                    new boolean[]{true, false},
                    new PressAction[]{
                        () -> drinkWater(box, 250L),
                        () -> resetWater(box)});
        });
        redraw(m);
        return box;
    }
    private static Map<String, Object> waterMap(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("هدف_مل", m.get("goal"));
        out.put("حالي_مل", m.get("current"));
        out.put("باقي_مل", norm(Math.max(0,
                num(m.get("goal")) - num(m.get("current")))));
        out.put("نسبة", waterPercent(m.get("current"), m.get("goal")));
        return out;
    }
    public static Object waterValue(Object view) {
        return waterMap(handle(view, "متتبع_شرب_ماء",
                               "قيمة_شرب_ماء"));
    }
    public static Object drinkWater(Object view, Object amount) {
        Map<String, Object> m = handle(view, "متتبع_شرب_ماء",
                                       "اشرب_ماء");
        double value = num(amount);
        if (value <= 0)
            throw new RuntimeException("كمية الماء لازم تكون موجبة");
        m.put("current", clamp(num(m.get("current")) + value,
                               0, num(m.get("goal")) * 2));
        redraw(m);
        fire(m, waterMap(m));
        return waterMap(m);
    }
    public static Object resetWater(Object view) {
        Map<String, Object> m = handle(view, "متتبع_شرب_ماء",
                                       "صفر_شرب_ماء");
        if (num(m.get("current")) != 0) {
            m.put("current", 0L);
            redraw(m);
            fire(m, waterMap(m));
        }
        return waterMap(m);
    }

    public static Object focusSessionsBoard(ViewGroup parent,
                                            Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "لوحة_جلسات_تركيز");
        long goal = (long) num(a[0]);
        if (goal <= 0)
            throw new RuntimeException(
                    "هدف جلسات التركيز لازم يكون موجباً");
        LinearLayout box = card(parent, false);
        Map<String, Object> m = state(box);
        m.put("__uis", "لوحة_جلسات_تركيز");
        m.put("goal", goal);
        m.put("done", a.length > 1
                ? (long) num(clamp(a[1], 0, goal)) : 0L);
        m.put("__cb", cb[0]);
        m.put("__view", box);
        head(box, "bolt", "لوحة جلسات تركيز");
        LinearLayout dyn = dynamic(box);
        m.put("__redraw", (Runnable) () -> {
            dyn.removeAllViews();
            Map<String, Object> value = sessionsMap(m);
            lineInto(dyn, "تم " + text(value.get("تم")) + " من "
                    + text(value.get("هدف")) + " جلسة · باقي "
                    + text(value.get("باقي")) + " · "
                    + text(value.get("نسبة")) + "%");
            progressInto(dyn, num(value.get("نسبة")) / 100);
            actionsInto(dyn, new String[]{"اكمل جلسة", "صفر"},
                    new boolean[]{true, false},
                    new PressAction[]{
                        () -> completeFocusSession(box),
                        () -> resetFocusSessions(box)});
        });
        redraw(m);
        return box;
    }
    private static Map<String, Object> sessionsMap(
            Map<String, Object> m) {
        long goal = (long) num(m.get("goal"));
        long done = (long) num(m.get("done"));
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("هدف", goal);
        out.put("تم", done);
        out.put("باقي", goal - done);
        out.put("نسبة", focusSessionPercent(done, goal));
        return out;
    }
    public static Object focusSessionsValue(Object view) {
        return sessionsMap(handle(view, "لوحة_جلسات_تركيز",
                                  "قيمة_جلسات_تركيز"));
    }
    public static Object completeFocusSession(Object view) {
        Map<String, Object> m = handle(view, "لوحة_جلسات_تركيز",
                                       "اكمل_جلسة_تركيز");
        long done = (long) num(m.get("done"));
        if (done < (long) num(m.get("goal"))) {
            m.put("done", done + 1);
            redraw(m);
            fire(m, sessionsMap(m));
        }
        return sessionsMap(m);
    }
    public static Object resetFocusSessions(Object view) {
        Map<String, Object> m = handle(view, "لوحة_جلسات_تركيز",
                                       "صفر_جلسات_تركيز");
        if ((long) num(m.get("done")) != 0) {
            m.put("done", 0L);
            redraw(m);
            fire(m, sessionsMap(m));
        }
        return sessionsMap(m);
    }
}
