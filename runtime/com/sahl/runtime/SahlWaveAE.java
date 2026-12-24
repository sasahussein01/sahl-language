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
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * موجة AE — أندرويد وتصميم: أعمدة لوغاريتمية ومتوسط متحرك
 * ونقاط زمنية وشريط حصص مقسم (Canvas)، منتقيات خط عربي
 * وتباعد بطاقات وحجم أيقونة وسرعة حركة، حقلا معرف طالب
 * ووزن جسم، وبطاقات ولوحات زجاجية (ورشة/قاعة/صيانة منزلية/
 * ادخار أسبوعي/عادات شهرية/نوم أسبوعي/تذكرة قطار/مراجعة
 * امتحان/درجات مواد/باقة انترنت). نفس دلالات wave_ae_android.py.
 * حدود: البيانات المعطاة حالة وردود، مش حجز ولا صيانة ولا
 * بنك ولا قياس صحي ولا سكك حديد ولا مدرسة ولا اتصالات
 * حقيقية؛ منتقي الخط ملف معلن يوفره التطبيق، والتباعد
 * وحجم الأيقونة وسرعة الحركة قيم معلنة، ومؤشر كتلة الجسم
 * حساب تقريبي مش تشخيص؛ الزجاج تدرج شفاف بلمعة وحدود،
 * والضبابية الحقيقية في زجاج_سائل (موجة 13) على API 31+.
 */
public final class SahlWaveAE {
    private SahlWaveAE() {}

    private static final int[] PALETTE = {
        0xFF256B57, 0xFF4E8A74, 0xFF8A6D3B,
        0xFF2C6E7F, 0xFF7FB894, 0xFFB08968,
        0xFF5B7A6F, 0xFF9C7B54};
    private static final String[][] FONTS = {
        {"هادي", "fonts/plex.ttf", "400"},
        {"كلاسيكي", "fonts/plex-classic.ttf", "400"},
        {"عريض", "fonts/plex-semibold.ttf", "600"},
        {"خفيف", "fonts/plex-light.ttf", "300"}};
    private static final String[][] SPACINGS = {
        {"مضغوط", "8"}, {"متوازن", "16"}, {"واسع", "24"},
        {"فسيح", "32"}};
    private static final String[][] ICON_SIZES = {
        {"صغيرة", "18"}, {"عادية", "24"}, {"كبيرة", "32"},
        {"ضخمة", "40"}};
    private static final String[][] MOTION_SPEEDS = {
        {"هادئة", "450"}, {"عادية", "300"}, {"سريعة", "180"},
        {"فورية", "0"}};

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
            if (kind.equals(m.get("__uiAE"))) return m;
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
        Map<String, Object> m = state(box);
        m.put("__uiAE", kind);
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
            List<Map<String, Object>> items, String key) {
        List<String> out = new ArrayList<>();
        for (Map<String, Object> m : items) out.add(text(m.get(key)));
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
    public static Object logScale(Object value, Object maximum) {
        double v = num(value), top = num(maximum);
        if (top <= 1) return (v >= top && v > 0) ? 100L : 0L;
        if (v <= 1) return 0L;
        return round1(Math.max(0, Math.min(1,
                Math.log10(v) / Math.log10(top))) * 100);
    }
    public static Object movingAverages(Object values, Object window) {
        List<Object> out = new ArrayList<>();
        List<Object> raw = listOf(values);
        if (raw == null) return out;
        int w = (int) num(window);
        if (w < 1 || w > raw.size()) return out;
        for (int i = 0; i + w <= raw.size(); i++) {
            double total = 0;
            for (int j = i; j < i + w; j++) total += num(raw.get(j));
            out.add(round2(total / w));
        }
        return out;
    }
    public static Object timelineTitles(Object events) {
        List<Object[]> rows = new ArrayList<>();
        List<Object> raw = listOf(events);
        if (raw != null) {
            for (Object item : raw) {
                Map<String, Object> m = mapOf(item);
                List<Object> pair = listOf(item);
                String title;
                double day;
                if (m != null) {
                    title = text(getAny(m, "عنوان", "title"));
                    day = num(getAny(m, "يوم", "day"));
                } else if (pair != null && pair.size() >= 2) {
                    title = text(pair.get(0));
                    day = num(pair.get(1));
                } else continue;
                if (!title.isEmpty()) rows.add(new Object[]{day, title});
            }
        }
        rows.sort((x, y) -> Double.compare((Double) x[0], (Double) y[0]));
        List<Object> out = new ArrayList<>();
        for (Object[] r : rows) out.add(r[1]);
        return out;
    }
    public static Object sharePercents(Object values) {
        List<Object> out = new ArrayList<>();
        List<Object> raw = listOf(values);
        if (raw == null) return out;
        double total = 0;
        for (Object v : raw) total += Math.max(0, num(v));
        for (Object v : raw)
            out.add(total <= 0 ? 0L
                    : round1(Math.max(0, num(v)) / total * 100));
        return out;
    }
    public static Object arabicFontProfile(Object name) {
        String wanted = text(name).trim();
        Map<String, Object> out = new LinkedHashMap<>();
        for (String[] row : FONTS) {
            if (row[0].equals(wanted)) {
                out.put("اسم", row[0]);
                out.put("ملف", row[1]);
                out.put("وزن", Long.parseLong(row[2]));
                return out;
            }
        }
        out.put("اسم", "");
        out.put("ملف", "");
        out.put("وزن", 0L);
        return out;
    }
    private static Object tableValue(String[][] table, Object name) {
        String wanted = text(name).trim();
        for (String[] row : table)
            if (row[0].equals(wanted))
                return Long.parseLong(row[1]);
        return -1L;
    }
    public static Object cardSpacingDp(Object name) {
        return tableValue(SPACINGS, name);
    }
    public static Object normalizeStudentId(Object value) {
        String t = arabicDigits(text(value).trim()).toUpperCase()
                .replaceAll("[\\s_]+", "-");
        java.util.regex.Matcher m = java.util.regex.Pattern
                .compile("ST-(\\d{4})-(\\d{1,6})").matcher(t);
        if (!m.matches()) return "";
        return String.format("ST-%s-%04d", m.group(1),
                Integer.parseInt(m.group(2)));
    }
    public static Object isValidStudentId(Object value) {
        return !text(normalizeStudentId(value)).isEmpty();
    }
    public static Object bodyMassIndex(Object weightKg, Object heightCm) {
        double height = num(heightCm) / 100;
        if (height <= 0 || num(weightKg) <= 0) return 0L;
        return round1(num(weightKg) / (height * height));
    }
    public static Object bodyWeightLabel(Object bmi) {
        double v = num(bmi);
        if (v <= 0) return "غير محسوب";
        if (v < 18.5) return "أقل من الطبيعي";
        if (v < 25) return "طبيعي";
        if (v < 30) return "زائد";
        return "سمنة";
    }
    public static Object iconSizeDp(Object name) {
        return tableValue(ICON_SIZES, name);
    }
    public static Object motionDurationMs(Object name) {
        return tableValue(MOTION_SPEEDS, name);
    }
    public static Object workshopSeatsLeft(Object total, Object taken) {
        return (long) Math.max(0, (int) num(total) - (int) num(taken));
    }
    public static Object hallBookingTotal(Object hours, Object price) {
        return round2(Math.max(0, num(hours))
                * Math.max(0, num(price)));
    }
    public static Object maintenanceDueCount(Object items) {
        long count = 0;
        List<Object> raw = listOf(items);
        if (raw != null) {
            for (Object item : raw) {
                Map<String, Object> m = mapOf(item);
                if (m != null) {
                    double every = num(getAny(m, "كل_أيام", "every"));
                    double passed = num(getAny(m, "مر_أيام", "passed"));
                    if (every > 0 && passed >= every) count++;
                }
            }
        }
        return count;
    }
    public static Object weeklySavingNeeded(Object goal, Object saved,
                                            Object weeks) {
        double left = num(goal) - num(saved);
        if (left <= 0 || (int) num(weeks) <= 0) return 0L;
        return round2(left / (int) num(weeks));
    }
    public static Object habitMonthPercent(Object done, Object total) {
        if (num(total) <= 0) return 0L;
        return round1(Math.max(0, Math.min(num(total), num(done)))
                / num(total) * 100);
    }
    public static Object sleepWeekAverage(Object values) {
        List<Object> raw = listOf(values);
        if (raw == null || raw.isEmpty()) return 0L;
        double total = 0;
        for (Object v : raw) total += Math.max(0, num(v));
        return round1(total / raw.size());
    }
    public static Object trainTicketTotal(Object price, Object seats) {
        return round2(Math.max(0, num(price))
                * Math.max(0, (int) num(seats)));
    }
    public static Object examReviewPercent(Object done, Object total) {
        return habitMonthPercent(done, total);
    }
    public static Object subjectGradesAverage(Object items) {
        double total = 0, weights = 0;
        List<Object> raw = listOf(items);
        if (raw != null) {
            for (Object item : raw) {
                Map<String, Object> m = mapOf(item);
                double grade, weight;
                if (m != null) {
                    grade = num(getAny(m, "درجة", "grade"));
                    Object w = getAny(m, "وزن", "weight");
                    weight = w == null ? 1 : num(w);
                } else {
                    grade = num(item);
                    weight = 1;
                }
                if (weight > 0) {
                    total += grade * weight;
                    weights += weight;
                }
            }
        }
        if (weights <= 0) return 0L;
        return round1(total / weights);
    }
    public static Object internetBundleLeft(Object total, Object used) {
        return round2(Math.max(0, num(total) - num(used)));
    }
    public static Object androidAeComponents() {
        return new ArrayList<>(Arrays.asList(
                "رسم_أعمدة_لوغاريتمية", "رسم_متوسط_متحرك",
                "رسم_نقاط_زمنية", "رسم_شريط_حصص_مقسم",
                "منتقي_خط_عربي_واجهة", "منتقي_تباعد_بطاقات",
                "حقل_معرف_طالب", "حقل_وزن_جسم",
                "منتقي_حجم_أيقونة_واجهة", "منتقي_سرعة_حركة_واجهة",
                "بطاقة_ورشة_عمل_زجاجية", "بطاقة_حجز_قاعة_زجاجية",
                "لوحة_صيانة_منزلية", "مخطط_ادخار_أسبوعي",
                "متتبع_عادات_شهرية", "لوحة_نوم_أسبوعي",
                "بطاقة_تذكرة_قطار_زجاجية", "قائمة_مراجعة_امتحان",
                "لوحة_درجات_مواد", "بطاقة_باقة_انترنت_زجاجية"));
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
    private static List<Map<String, Object>> namedItems(
            Object value, int lo, int hi, String label,
            String[][] fields) {
        List<Map<String, Object>> out = new ArrayList<>();
        List<String> names = new ArrayList<>();
        for (Object item : items(value, lo, hi, label)) {
            Map<String, Object> m = mapOf(item);
            List<Object> pair = listOf(item);
            String name;
            if (m != null) {
                name = text(m.containsKey("اسم") ? m.get("اسم")
                        : m.containsKey("name") ? m.get("name")
                        : getAny(m, "عنوان", "title"));
            } else if (pair != null && !pair.isEmpty()) {
                name = text(pair.get(0));
            } else name = text(item);
            if (name.isEmpty() || names.contains(name))
                throw new RuntimeException("عنصر " + label
                        + " من غير اسم أو اسمه مكرر");
            names.add(name);
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("اسم", name);
            for (int i = 0; i < fields.length; i++) {
                Object v = null;
                if (m != null) v = getAny(m, fields[i][0], fields[i][1]);
                else if (pair != null && i + 1 < pair.size())
                    v = pair.get(i + 1);
                o.put(fields[i][0], v);
            }
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateLogBars(Object v) {
        List<Map<String, Object>> rows = namedItems(
                v, 2, 12, "رسم_أعمدة_لوغاريتمية",
                new String[][]{{"قيمة", "value"}});
        double top = 0;
        for (Map<String, Object> r : rows) {
            double value = num(r.get("قيمة"));
            if (value < 1) throw new RuntimeException(
                    "قيم الأعمدة اللوغاريتمية لازم تكون 1 أو أكتر");
            top = Math.max(top, value);
        }
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : rows) {
            double value = num(r.get("قيمة"));
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("عنوان", r.get("اسم"));
            o.put("قيمة", norm(value));
            o.put("لوغاريتم", round2(Math.log10(value)));
            o.put("نسبة", logScale(value, top));
            out.add(o);
        }
        return out;
    }
    private static Map<String, Object> validateMoving(
            Object values, Object window) {
        List<Object> raw = items(values, 3, 60, "رسم_متوسط_متحرك");
        List<Object> vals = new ArrayList<>();
        for (Object x : raw) {
            double n = num(x);
            if (n < 0) throw new RuntimeException(
                    "قيم المتوسط المتحرك ماينفعش تكون سالبة");
            vals.add(norm(n));
        }
        int w = window == null ? 3 : (int) num(window);
        if (w < 2 || w > Math.min(10, vals.size()))
            throw new RuntimeException(
                    "نافذة المتوسط المتحرك لازم 2..10 وبحد عدد القيم");
        List<Object> averages = listOf(movingAverages(vals, w));
        double top = 0;
        for (Object x : averages) top = Math.max(top, num(x));
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("قيم", vals);
        out.put("نافذة", (long) w);
        out.put("متوسطات", averages);
        out.put("آخر", averages.get(averages.size() - 1));
        out.put("أعلى_متوسط", norm(top));
        return out;
    }
    private static List<Map<String, Object>> validateTimeline(Object v) {
        List<Map<String, Object>> rows = namedItems(
                v, 2, 12, "رسم_نقاط_زمنية",
                new String[][]{{"يوم", "day"}});
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : rows) {
            double day = num(r.get("يوم"));
            if (day < 0 || day > 365) throw new RuntimeException(
                    "يوم الحدث الزمني لازم 0..365");
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("عنوان", r.get("اسم"));
            o.put("يوم", norm(day));
            out.add(o);
        }
        out.sort((x, y) -> Double.compare(
                num(x.get("يوم")), num(y.get("يوم"))));
        Double previous = null;
        for (Map<String, Object> entry : out) {
            double day = num(entry.get("يوم"));
            entry.put("بعد_السابق", previous == null ? 0L
                    : norm(day - previous));
            previous = day;
        }
        return out;
    }
    private static List<Map<String, Object>> validateShares(Object v) {
        List<Map<String, Object>> rows = namedItems(
                v, 2, 8, "رسم_شريط_حصص_مقسم",
                new String[][]{{"قيمة", "value"}});
        List<Object> vals = new ArrayList<>();
        for (Map<String, Object> r : rows) {
            double value = num(r.get("قيمة"));
            if (value <= 0) throw new RuntimeException(
                    "قيم الحصص لازم تكون موجبة");
            vals.add(norm(value));
        }
        List<Object> percents = listOf(sharePercents(vals));
        List<Map<String, Object>> out = new ArrayList<>();
        for (int i = 0; i < rows.size(); i++) {
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("اسم", rows.get(i).get("اسم"));
            o.put("قيمة", vals.get(i));
            o.put("نسبة", percents.get(i));
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateMaintenance(
            Object v) {
        List<Map<String, Object>> rows = namedItems(
                v, 1, 20, "لوحة_صيانة_منزلية",
                new String[][]{{"كل_أيام", "every"},
                               {"مر_أيام", "passed"}});
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : rows) {
            int every = r.get("كل_أيام") == null ? 30
                    : (int) num(r.get("كل_أيام"));
            int passed = r.get("مر_أيام") == null ? 0
                    : (int) num(r.get("مر_أيام"));
            if (every <= 0 || passed < 0)
                throw new RuntimeException(
                        "أيام الصيانة لازم كل_أيام موجب ومر_أيام غير سالب");
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("اسم", r.get("اسم"));
            o.put("كل_أيام", (long) every);
            o.put("مر_أيام", (long) passed);
            o.put("مستحقة", passed >= every);
            o.put("باقي_أيام", (long) Math.max(0, every - passed));
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateExamReview(
            Object v) {
        List<Map<String, Object>> rows = namedItems(
                v, 1, 30, "قائمة_مراجعة_امتحان",
                new String[][]{{"تم", "done"}});
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : rows) {
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("اسم", r.get("اسم"));
            o.put("تم", Boolean.TRUE.equals(r.get("تم")));
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateGrades(Object v) {
        List<Map<String, Object>> rows = namedItems(
                v, 1, 20, "لوحة_درجات_مواد",
                new String[][]{{"درجة", "grade"}, {"وزن", "weight"}});
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> r : rows) {
            double grade = num(r.get("درجة"));
            double weight = r.get("وزن") == null ? 1
                    : num(r.get("وزن"));
            if (grade < 0 || grade > 100)
                throw new RuntimeException("درجة المادة لازم 0..100");
            if (weight <= 0)
                throw new RuntimeException(
                        "وزن المادة لازم يكون موجباً");
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("اسم", r.get("اسم"));
            o.put("درجة", norm(grade));
            o.put("وزن", norm(weight));
            out.add(o);
        }
        return out;
    }

    // ---------------- رسوم Canvas ----------------
    private interface ChartDraw {
        void draw(Canvas canvas, int w, int h, Context c);
    }
    private static View chartView(Context c, ChartDraw draw) {
        View v = new View(c) {
            @Override protected void onDraw(Canvas canvas) {
                super.onDraw(canvas);
                draw.draw(canvas, getWidth(), getHeight(), c);
            }
        };
        v.setLayoutParams(new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(c, 190)));
        return v;
    }
    private static Paint paint(int color, float width) {
        Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        p.setColor(color);
        p.setStrokeWidth(width);
        return p;
    }
    private static void drawText(Canvas canvas, Context c, String s,
                                 float x, float y, int color,
                                 boolean center) {
        Paint p = paint(color, 1);
        p.setTextSize(dp(c, 11));
        p.setTypeface(SahlUI.font(false));
        p.setTextAlign(center ? Paint.Align.CENTER : Paint.Align.LEFT);
        canvas.drawText(s, x, y, p);
    }

    public static Object logBarChart(ViewGroup parent, Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "رسم_أعمدة_لوغاريتمية");
        LinearLayout box = card(parent, false, "رسم_أعمدة_لوغاريتمية",
                "apps", "أعمدة لوغاريتمية");
        Map<String, Object> m = state(box);
        m.put("value", validateLogBars(a[0]));
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            @SuppressWarnings("unchecked")
            List<Map<String, Object>> bars =
                    (List<Map<String, Object>>) m.get("value");
            content.addView(chartView(box.getContext(),
                    (canvas, w, h, c) -> {
                float base = h - dp(c, 28);
                float top = dp(c, 16);
                canvas.drawLine(dp(c, 8), base, w - dp(c, 8), base,
                        paint(SahlUI.OUTLINE, dp(c, 1)));
                float slot = (w - dp(c, 16)) / bars.size();
                for (int i = 0; i < bars.size(); i++) {
                    Map<String, Object> bar = bars.get(i);
                    float bh = (float) (num(bar.get("نسبة")) / 100
                            * (base - top));
                    float x0 = dp(c, 8) + i * slot + slot * 0.18f;
                    float x1 = dp(c, 8) + (i + 1) * slot
                            - slot * 0.18f;
                    canvas.drawRoundRect(new RectF(
                            x0, base - Math.max(bh, dp(c, 3)), x1, base),
                            dp(c, 5), dp(c, 5),
                            paint(PALETTE[i % PALETTE.length], 1));
                    drawText(canvas, c, text(bar.get("قيمة")),
                            (x0 + x1) / 2, base - bh - dp(c, 4),
                            SahlUI.TEXT_DIM, true);
                    drawText(canvas, c, text(bar.get("عنوان")),
                            dp(c, 8) + i * slot + slot / 2,
                            h - dp(c, 8), SahlUI.TEXT_DIM, true);
                }
            }));
            Map<String, Object> topBar = bars.get(0);
            for (Map<String, Object> bar : bars)
                if (num(bar.get("قيمة")) > num(topBar.get("قيمة")))
                    topBar = bar;
            infoLine(content, "الأعلى: " + text(topBar.get("عنوان"))
                    + " (" + text(topBar.get("قيمة")) + ")");
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    @SuppressWarnings("unchecked")
    private static List<Map<String, Object>> logBarsOf(
            Object view, String name) {
        return (List<Map<String, Object>>) handle(
                view, "رسم_أعمدة_لوغاريتمية", name).get("value");
    }
    public static Object logBarsValue(Object view) {
        return copyMaps(logBarsOf(view, "قيمة_أعمدة_لوغاريتمية"));
    }
    public static Object updateLogBars(Object view, Object bars) {
        Map<String, Object> m = handle(view, "رسم_أعمدة_لوغاريتمية",
                "حدث_أعمدة_لوغاريتمية");
        m.put("value", validateLogBars(bars));
        redraw(m);
        List<Map<String, Object>> out = copyMaps(
                logBarsOf(view, "حدث_أعمدة_لوغاريتمية"));
        fire(m, out);
        return out;
    }
    public static Object logBarsTop(Object view) {
        Map<String, Object> top = null;
        for (Map<String, Object> bar
                : logBarsOf(view, "أعلى_عمود_لوغاريتمي"))
            if (top == null
                    || num(bar.get("قيمة")) > num(top.get("قيمة")))
                top = bar;
        return new LinkedHashMap<>(top);
    }

    public static Object movingAverageChart(ViewGroup parent,
                                            Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "رسم_متوسط_متحرك");
        LinearLayout box = card(parent, false, "رسم_متوسط_متحرك",
                "auto_awesome", "متوسط متحرك");
        Map<String, Object> m = state(box);
        m.put("value", validateMoving(a[0],
                a.length > 1 ? a[1] : 3L));
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            @SuppressWarnings("unchecked")
            Map<String, Object> value =
                    (Map<String, Object>) m.get("value");
            List<Object> vals = listOf(value.get("قيم"));
            List<Object> averages = listOf(value.get("متوسطات"));
            content.addView(chartView(box.getContext(),
                    (canvas, w, h, c) -> {
                double max = 0;
                for (Object v : vals) max = Math.max(max, num(v));
                float left = dp(c, 14), right = w - dp(c, 14);
                float base = h - dp(c, 24), top = dp(c, 14);
                canvas.drawLine(left, base, right, base,
                        paint(SahlUI.OUTLINE, dp(c, 1)));
                Paint raw = paint(0x887FB894, dp(c, 2));
                raw.setStyle(Paint.Style.STROKE);
                raw.setStrokeCap(Paint.Cap.ROUND);
                Paint avg = paint(PALETTE[0], dp(c, 3));
                avg.setStyle(Paint.Style.STROKE);
                avg.setStrokeCap(Paint.Cap.ROUND);
                float px = 0, py = 0;
                for (int i = 0; i < vals.size(); i++) {
                    float x = vals.size() == 1 ? left
                            : left + (right - left) * i
                                    / (vals.size() - 1);
                    float y = max <= 0 ? base : base - (float) (
                            num(vals.get(i)) / max * (base - top));
                    if (i > 0) canvas.drawLine(px, py, x, y, raw);
                    canvas.drawCircle(x, y, dp(c, 3),
                            paint(PALETTE[2], 1));
                    px = x;
                    py = y;
                }
                int window = (int) num(value.get("نافذة"));
                px = 0;
                py = 0;
                for (int i = 0; i < averages.size(); i++) {
                    int at = i + window - 1;
                    float x = vals.size() == 1 ? left
                            : left + (right - left) * at
                                    / (vals.size() - 1);
                    float y = max <= 0 ? base : base - (float) (
                            num(averages.get(i)) / max * (base - top));
                    if (i > 0) canvas.drawLine(px, py, x, y, avg);
                    px = x;
                    py = y;
                }
            }));
            infoLine(content, "آخر متوسط: " + text(value.get("آخر"))
                    + " — نافذة " + text(value.get("نافذة")));
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    @SuppressWarnings("unchecked")
    private static Map<String, Object> movingOf(Object view,
                                                String name) {
        Map<String, Object> value = (Map<String, Object>) handle(
                view, "رسم_متوسط_متحرك", name).get("value");
        Map<String, Object> out = new LinkedHashMap<>(value);
        out.put("قيم", new ArrayList<>(listOf(value.get("قيم"))));
        out.put("متوسطات",
                new ArrayList<>(listOf(value.get("متوسطات"))));
        return out;
    }
    public static Object movingAverageValue(Object view) {
        return movingOf(view, "قيمة_متوسط_متحرك");
    }
    public static Object updateMovingAverage(Object view,
                                             Object... args) {
        arity(args, 1, 2, "حدث_متوسط_متحرك");
        Map<String, Object> m = handle(view, "رسم_متوسط_متحرك",
                "حدث_متوسط_متحرك");
        Object window = args.length > 1 ? args[1]
                : movingOf(view, "حدث_متوسط_متحرك").get("نافذة");
        m.put("value", validateMoving(args[0], window));
        redraw(m);
        Map<String, Object> out = movingOf(view, "حدث_متوسط_متحرك");
        fire(m, out);
        return out;
    }
    public static Object movingAverageLast(Object view) {
        return movingOf(view, "آخر_متوسط_متحرك").get("آخر");
    }

    public static Object timelineDotsChart(ViewGroup parent,
                                           Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "رسم_نقاط_زمنية");
        LinearLayout box = card(parent, false, "رسم_نقاط_زمنية",
                "schedule", "نقاط زمنية");
        Map<String, Object> m = state(box);
        m.put("value", validateTimeline(a[0]));
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            @SuppressWarnings("unchecked")
            List<Map<String, Object>> events =
                    (List<Map<String, Object>>) m.get("value");
            content.addView(chartView(box.getContext(),
                    (canvas, w, h, c) -> {
                float left = dp(c, 24), right = w - dp(c, 24);
                float cy = h / 2f;
                double maxDay = 1;
                for (Map<String, Object> e : events)
                    maxDay = Math.max(maxDay, num(e.get("يوم")));
                canvas.drawLine(left, cy, right, cy,
                        paint(SahlUI.OUTLINE, dp(c, 2)));
                for (int i = 0; i < events.size(); i++) {
                    Map<String, Object> e = events.get(i);
                    float x = left + (float) (num(e.get("يوم"))
                            / maxDay * (right - left));
                    canvas.drawCircle(x, cy, dp(c, 7),
                            paint(PALETTE[i % PALETTE.length], 1));
                    boolean above = i % 2 == 0;
                    drawText(canvas, c, text(e.get("عنوان")), x,
                            above ? cy - dp(c, 18) : cy + dp(c, 28),
                            SahlUI.TEXT, true);
                    drawText(canvas, c, text(e.get("يوم")) + " يوم", x,
                            above ? cy - dp(c, 34) : cy + dp(c, 44),
                            SahlUI.TEXT_DIM, true);
                }
            }));
            infoLine(content, "الأقرب: "
                    + text(events.get(0).get("عنوان")) + " بعد "
                    + text(events.get(0).get("يوم")) + " يوم");
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    @SuppressWarnings("unchecked")
    private static List<Map<String, Object>> timelineOf(
            Object view, String name) {
        return (List<Map<String, Object>>) handle(
                view, "رسم_نقاط_زمنية", name).get("value");
    }
    public static Object timelineValue(Object view) {
        return copyMaps(timelineOf(view, "قيمة_نقاط_زمنية"));
    }
    public static Object updateTimeline(Object view, Object events) {
        Map<String, Object> m = handle(view, "رسم_نقاط_زمنية",
                "حدث_نقاط_زمنية");
        m.put("value", validateTimeline(events));
        redraw(m);
        List<Map<String, Object>> out = copyMaps(
                timelineOf(view, "حدث_نقاط_زمنية"));
        fire(m, out);
        return out;
    }
    public static Object timelineNext(Object view) {
        return new LinkedHashMap<>(
                timelineOf(view, "أقرب_حدث_زمني").get(0));
    }

    public static Object segmentedShareBar(ViewGroup parent,
                                           Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "رسم_شريط_حصص_مقسم");
        LinearLayout box = card(parent, false, "رسم_شريط_حصص_مقسم",
                "apps", "حصص مقسمة");
        Map<String, Object> m = state(box);
        m.put("value", validateShares(a[0]));
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            @SuppressWarnings("unchecked")
            List<Map<String, Object>> shares =
                    (List<Map<String, Object>>) m.get("value");
            content.addView(chartView(box.getContext(),
                    (canvas, w, h, c) -> {
                float left = dp(c, 10), right = w - dp(c, 10);
                float top = dp(c, 42), bottom = dp(c, 92);
                float x = left;
                for (int i = 0; i < shares.size(); i++) {
                    Map<String, Object> share = shares.get(i);
                    float width = (float) (num(share.get("نسبة"))
                            / 100 * (right - left));
                    canvas.drawRoundRect(new RectF(
                            x + 1, top, x + Math.max(width, 2) - 1,
                            bottom), dp(c, 6), dp(c, 6),
                            paint(PALETTE[i % PALETTE.length], 1));
                    if (width > dp(c, 34))
                        drawText(canvas, c,
                                text(share.get("نسبة")) + "%",
                                x + width / 2, (top + bottom) / 2
                                        + dp(c, 4), 0xFFFFFFFF, true);
                    x += width;
                }
                float legendY = bottom + dp(c, 30);
                for (int i = 0; i < shares.size(); i++) {
                    Map<String, Object> share = shares.get(i);
                    float lx = left + (i % 3) * (right - left) / 3f;
                    float ly = legendY + (i / 3) * dp(c, 26);
                    canvas.drawCircle(lx + dp(c, 6), ly - dp(c, 4),
                            dp(c, 5),
                            paint(PALETTE[i % PALETTE.length], 1));
                    Paint p = paint(SahlUI.TEXT_DIM, 1);
                    p.setTextSize(dp(c, 11));
                    p.setTypeface(SahlUI.font(false));
                    canvas.drawText(text(share.get("اسم")) + " "
                            + text(share.get("نسبة")) + "%",
                            lx + dp(c, 16), ly, p);
                }
            }));
            Map<String, Object> topShare = shares.get(0);
            for (Map<String, Object> share : shares)
                if (num(share.get("قيمة")) > num(topShare.get("قيمة")))
                    topShare = share;
            infoLine(content, "أكبر حصة: " + text(topShare.get("اسم"))
                    + " (" + text(topShare.get("نسبة")) + "%)");
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    @SuppressWarnings("unchecked")
    private static List<Map<String, Object>> sharesOf(
            Object view, String name) {
        return (List<Map<String, Object>>) handle(
                view, "رسم_شريط_حصص_مقسم", name).get("value");
    }
    public static Object sharesValue(Object view) {
        return copyMaps(sharesOf(view, "قيمة_حصص_مقسم"));
    }
    public static Object updateShares(Object view, Object shares) {
        Map<String, Object> m = handle(view, "رسم_شريط_حصص_مقسم",
                "حدث_حصص_مقسم");
        m.put("value", validateShares(shares));
        redraw(m);
        List<Map<String, Object>> out = copyMaps(
                sharesOf(view, "حدث_حصص_مقسم"));
        fire(m, out);
        return out;
    }
    public static Object sharesTop(Object view) {
        Map<String, Object> top = null;
        for (Map<String, Object> share
                : sharesOf(view, "أكبر_حصة_مقسمة"))
            if (top == null
                    || num(share.get("قيمة")) > num(top.get("قيمة")))
                top = share;
        return new LinkedHashMap<>(top);
    }

    // ---------------- منتقيات وحقول ----------------
    private interface Normalizer {
        String normalize(Object value);
    }
    private static Object optionPicker(ViewGroup parent, Object[] args,
                                       String kind, String iconName,
                                       List<String> options,
                                       String fallback,
                                       Normalizer normalizer) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, kind);
        String value = a.length > 1 ? normalizer.normalize(a[1])
                : fallback;
        if (value == null) throw new RuntimeException(
                kind + " اختيار مش معروف «" + text(a[1]) + "»");
        LinearLayout box = card(parent, false, kind, iconName,
                text(a[0]));
        Map<String, Object> m = state(box);
        m.put("title", text(a[0]));
        m.put("options", options);
        m.put("value", value);
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            Context c = box.getContext();
            for (int i = 0; i < options.size(); i += 3) {
                LinearLayout r = row(c);
                for (int j = i; j < Math.min(i + 3, options.size());
                        j++) {
                    String option = options.get(j);
                    TextView pill = pill(c, option,
                            option.equals(m.get("value")));
                    LinearLayout.LayoutParams lp = weight();
                    lp.setMarginEnd(dp(c, 6));
                    pill.setOnClickListener(v ->
                            setValue(m, "value", option));
                    r.addView(pill, lp);
                }
                content.addView(r, SahlUI.lp(content, 4));
            }
            infoLine(content, "المختار: " + text(m.get("value")));
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    private static Object setOption(Object view, String kind,
                                    String name, Object value,
                                    Normalizer normalizer) {
        Map<String, Object> m = handle(view, kind, name);
        String normalized = normalizer.normalize(value);
        if (normalized == null) throw new RuntimeException(
                name + " اختيار مش معروف «" + text(value) + "»");
        setValue(m, "value", normalized);
        return m.get("value");
    }
    private static String normTable(String[][] table, Object v) {
        String name = text(v).trim();
        for (String[] row : table)
            if (row[0].equals(name)) return name;
        return null;
    }
    private static List<String> tableNames(String[][] table) {
        List<String> out = new ArrayList<>();
        for (String[] row : table) out.add(row[0]);
        return out;
    }

    public static Object arabicFontPicker(ViewGroup parent,
                                          Object... args) {
        return optionPicker(parent, args, "منتقي_خط_عربي_واجهة",
                "edit", tableNames(FONTS), "هادي",
                v -> normTable(FONTS, v));
    }
    public static Object arabicFontValue(Object view) {
        return handle(view, "منتقي_خط_عربي_واجهة",
                "قيمة_خط_عربي").get("value");
    }
    public static Object setArabicFont(Object view, Object value) {
        return setOption(view, "منتقي_خط_عربي_واجهة", "عين_خط_عربي",
                value, v -> normTable(FONTS, v));
    }
    public static Object arabicFontProfileOf(Object view) {
        return arabicFontProfile(arabicFontValue(view));
    }

    public static Object cardSpacingPicker(ViewGroup parent,
                                           Object... args) {
        return optionPicker(parent, args, "منتقي_تباعد_بطاقات",
                "tune", tableNames(SPACINGS), "متوازن",
                v -> normTable(SPACINGS, v));
    }
    public static Object cardSpacingValue(Object view) {
        return handle(view, "منتقي_تباعد_بطاقات",
                "قيمة_تباعد_بطاقات").get("value");
    }
    public static Object setCardSpacing(Object view, Object value) {
        return setOption(view, "منتقي_تباعد_بطاقات",
                "عين_تباعد_بطاقات", value,
                v -> normTable(SPACINGS, v));
    }
    public static Object cardSpacingDpOf(Object view) {
        return cardSpacingDp(cardSpacingValue(view));
    }

    public static Object iconSizePicker(ViewGroup parent,
                                        Object... args) {
        return optionPicker(parent, args, "منتقي_حجم_أيقونة_واجهة",
                "apps", tableNames(ICON_SIZES), "عادية",
                v -> normTable(ICON_SIZES, v));
    }
    public static Object iconSizeValue(Object view) {
        return handle(view, "منتقي_حجم_أيقونة_واجهة",
                "قيمة_حجم_أيقونة").get("value");
    }
    public static Object setIconSize(Object view, Object value) {
        return setOption(view, "منتقي_حجم_أيقونة_واجهة",
                "عين_حجم_أيقونة", value,
                v -> normTable(ICON_SIZES, v));
    }
    public static Object iconSizeDpOf(Object view) {
        return iconSizeDp(iconSizeValue(view));
    }

    public static Object motionSpeedPicker(ViewGroup parent,
                                           Object... args) {
        return optionPicker(parent, args, "منتقي_سرعة_حركة_واجهة",
                "bolt", tableNames(MOTION_SPEEDS), "عادية",
                v -> normTable(MOTION_SPEEDS, v));
    }
    public static Object motionSpeedValue(Object view) {
        return handle(view, "منتقي_سرعة_حركة_واجهة",
                "قيمة_سرعة_حركة").get("value");
    }
    public static Object setMotionSpeed(Object view, Object value) {
        return setOption(view, "منتقي_سرعة_حركة_واجهة",
                "عين_سرعة_حركة", value,
                v -> normTable(MOTION_SPEEDS, v));
    }
    public static Object motionDurationOf(Object view) {
        return motionDurationMs(motionSpeedValue(view));
    }

    private static EditText styledInput(Context c, String value,
                                        int inputType,
                                        String description) {
        EditText input = new EditText(c);
        input.setText(value);
        input.setSingleLine(true);
        input.setInputType(inputType);
        input.setImeOptions(EditorInfo.IME_ACTION_DONE);
        input.setTextSize(15f * SahlUI.FONT_SCALE);
        input.setTextColor(SahlUI.TEXT);
        input.setTypeface(SahlUI.font(false));
        input.setPadding(dp(c, 14), dp(c, 10), dp(c, 14), dp(c, 10));
        input.setBackground(bg(c, SahlUI.SURFACE_HIGH, SahlUI.RADIUS));
        input.setContentDescription(description);
        return input;
    }

    public static Object studentIdInput(ViewGroup parent,
                                        Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "حقل_معرف_طالب");
        Object raw = a.length > 1 ? a[1] : "ST-2026-0001";
        String value = text(normalizeStudentId(raw));
        if (value.isEmpty()) throw new RuntimeException(
                "حقل_معرف_طالب قيمة مش صالحة «" + text(raw) + "»");
        LinearLayout box = card(parent, false, "حقل_معرف_طالب",
                "person", text(a[0]));
        Map<String, Object> m = state(box);
        m.put("title", text(a[0]));
        m.put("value", value);
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            Context c = box.getContext();
            EditText input = styledInput(c, text(m.get("value")),
                    InputType.TYPE_CLASS_TEXT
                            | InputType.TYPE_TEXT_FLAG_CAP_CHARACTERS,
                    text(a[0]));
            TextView error = label(c, "", 12.5f, 0xFF9C3B2E, false);
            Runnable commit = () -> {
                String normalized = text(normalizeStudentId(
                        input.getText().toString()));
                if (normalized.isEmpty()) {
                    error.setText("معرف مش صالح، الصيغة ST-YYYY-NNNN");
                    input.setText(text(m.get("value")));
                } else {
                    error.setText("");
                    input.setText(normalized);
                    setValue(m, "value", normalized);
                }
            };
            input.setOnFocusChangeListener((v, hasFocus) -> {
                if (!hasFocus) commit.run();
            });
            input.setOnEditorActionListener((v, actionId, event) -> {
                commit.run();
                return true;
            });
            content.addView(input, SahlUI.lp(content, 4));
            content.addView(error, SahlUI.lp(content, 2));
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    public static Object studentIdValue(Object view) {
        return handle(view, "حقل_معرف_طالب",
                "قيمة_معرف_طالب").get("value");
    }
    public static Object setStudentId(Object view, Object value) {
        Map<String, Object> m = handle(view, "حقل_معرف_طالب",
                "عين_معرف_طالب");
        String normalized = text(normalizeStudentId(value));
        if (normalized.isEmpty()) throw new RuntimeException(
                "عين_معرف_طالب قيمة مش صالحة «" + text(value) + "»");
        setValue(m, "value", normalized);
        return m.get("value");
    }
    public static Object studentIdValid(Object view) {
        return isValidStudentId(studentIdValue(view));
    }

    private static double[] parseWeight(Object kg, Object height) {
        double w = num(kg), h = num(height);
        if (w < 20 || w > 400)
            throw new RuntimeException("وزن الجسم لازم 20..400 كيلو");
        if (h < 80 || h > 250)
            throw new RuntimeException("طول الجسم لازم 80..250 سم");
        return new double[]{w, h};
    }
    private static Map<String, Object> weightValueOf(
            Map<String, Object> m) {
        Object bmi = bodyMassIndex(m.get("kg"), m.get("height"));
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("وزن", m.get("kg"));
        out.put("طول", m.get("height"));
        out.put("مؤشر", bmi);
        out.put("وصف", bodyWeightLabel(bmi));
        return out;
    }
    public static Object bodyWeightInput(ViewGroup parent,
                                         Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 3, "حقل_وزن_جسم");
        double[] vals = parseWeight(
                a.length > 1 ? a[1] : 70L,
                a.length > 2 ? a[2] : 170L);
        LinearLayout box = card(parent, false, "حقل_وزن_جسم",
                "favorite", text(a[0]));
        Map<String, Object> m = state(box);
        m.put("title", text(a[0]));
        m.put("kg", norm(vals[0]));
        m.put("height", norm(vals[1]));
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            Context c = box.getContext();
            EditText input = styledInput(c, text(m.get("kg")),
                    InputType.TYPE_CLASS_NUMBER
                            | InputType.TYPE_NUMBER_FLAG_DECIMAL,
                    text(a[0]));
            TextView error = label(c, "", 12.5f, 0xFF9C3B2E, false);
            Runnable commit = () -> {
                try {
                    double[] parsed = parseWeight(
                            input.getText().toString(),
                            m.get("height"));
                    error.setText("");
                    if (num(m.get("kg")) != parsed[0]) {
                        m.put("kg", norm(parsed[0]));
                        redraw(m);
                        fire(m, weightValueOf(m));
                    }
                } catch (RuntimeException e) {
                    error.setText(e.getMessage());
                    input.setText(text(m.get("kg")));
                }
            };
            input.setOnFocusChangeListener((v, hasFocus) -> {
                if (!hasFocus) commit.run();
            });
            input.setOnEditorActionListener((v, actionId, event) -> {
                commit.run();
                return true;
            });
            content.addView(input, SahlUI.lp(content, 4));
            content.addView(error, SahlUI.lp(content, 2));
            Map<String, Object> value = weightValueOf(m);
            infoLine(content, "المؤشر: " + text(value.get("مؤشر"))
                    + " — " + text(value.get("وصف"))
                    + " (حساب تقريبي)");
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    public static Object bodyWeightValue(Object view) {
        return weightValueOf(handle(view, "حقل_وزن_جسم",
                "قيمة_وزن_جسم"));
    }
    public static Object setBodyWeight(Object view, Object kg) {
        Map<String, Object> m = handle(view, "حقل_وزن_جسم",
                "عين_وزن_جسم");
        double[] vals = parseWeight(kg, m.get("height"));
        if (num(m.get("kg")) != vals[0]) {
            m.put("kg", norm(vals[0]));
            redraw(m);
            fire(m, weightValueOf(m));
        }
        return weightValueOf(m);
    }
    public static Object bodyWeightBmi(Object view) {
        return bodyWeightValue(view) instanceof Map
                ? ((Map<?, ?>) bodyWeightValue(view)).get("مؤشر")
                : 0L;
    }

    // ---------------- بطاقات ولوحات زجاجية ----------------
    private interface BoardLine {
        String line(Map<String, Object> item);
    }
    private interface BoardClick {
        void click(Map<String, Object> item);
    }
    private static Object board(ViewGroup parent, Object[] args,
                                String kind, String iconName,
                                String title,
                                List<Map<String, Object>> items,
                                BoardLine line, BoardClick click,
                                String hint) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, kind);
        LinearLayout box = card(parent, true, kind, iconName, title);
        Map<String, Object> m = state(box);
        m.put("items", items);
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            @SuppressWarnings("unchecked")
            List<Map<String, Object>> current =
                    (List<Map<String, Object>>) m.get("items");
            for (Map<String, Object> item : current) {
                Context c = box.getContext();
                LinearLayout r = row(c);
                r.setPadding(dp(c, 12), dp(c, 8), dp(c, 12), dp(c, 8));
                r.setBackground(bg(c, 0xB3FFFFFF, 18));
                TextView name = label(c, text(item.get("اسم")),
                        14f, SahlUI.TEXT, true);
                r.addView(name, weight());
                TextView detail = label(c, line.line(item), 13f,
                        SahlUI.TEXT_DIM, false);
                r.addView(detail);
                if (click != null) {
                    r.setClickable(true);
                    r.setFocusable(true);
                    r.setContentDescription(text(item.get("اسم")));
                    r.setOnClickListener(v -> {
                        click.click(item);
                        redraw(m);
                        fire(m, copyMaps(current));
                    });
                }
                content.addView(r, SahlUI.lp(content, 4));
            }
            if (hint != null && !hint.isEmpty()) infoLine(content, hint);
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    @SuppressWarnings("unchecked")
    private static List<Map<String, Object>> boardItems(
            Object view, String kind, String name) {
        return (List<Map<String, Object>>) handle(view, kind, name)
                .get("items");
    }

    private static Map<String, Object> workshopValueOf(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("مقاعد", m.get("total"));
        out.put("محجوزة", m.get("taken"));
        out.put("باقية", workshopSeatsLeft(m.get("total"),
                m.get("taken")));
        out.put("سعر", m.get("price"));
        out.put("حجزت", m.get("booked"));
        return out;
    }
    public static Object glassWorkshopCard(ViewGroup parent,
                                           Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 3, 4, "بطاقة_ورشة_عمل_زجاجية");
        int total = (int) num(a[1]), taken = (int) num(a[2]);
        if (total <= 0 || taken < 0 || taken > total)
            throw new RuntimeException("مقاعد الورشة مش صالحة");
        double price = a.length > 3 ? num(a[3]) : 0;
        if (price < 0) throw new RuntimeException(
                "سعر الورشة ماينفعش يكون سالباً");
        LinearLayout box = card(parent, true, "بطاقة_ورشة_عمل_زجاجية",
                "apps", text(a[0]));
        Map<String, Object> m = state(box);
        m.put("name", text(a[0]));
        m.put("total", (long) total);
        m.put("taken", (long) taken);
        m.put("price", norm(price));
        m.put("booked", false);
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            Map<String, Object> value = workshopValueOf(m);
            infoLine(content, "مقاعد باقية: "
                    + text(value.get("باقية")) + " من "
                    + text(value.get("مقاعد")) + " — السعر "
                    + text(value.get("سعر")) + " ج.م");
            progress(content, total == 0 ? 0
                    : (double) (long) m.get("taken") / total,
                    SahlUI.ACCENT);
            boolean booked = Boolean.TRUE.equals(m.get("booked"));
            actionButton(content, booked ? "إلغاء الحجز" : "احجز مقعد",
                    !booked, () -> toggleWorkshopBooking(box));
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    public static Object workshopValue(Object view) {
        return workshopValueOf(handle(view, "بطاقة_ورشة_عمل_زجاجية",
                "قيمة_ورشة_عمل"));
    }
    public static Object toggleWorkshopBooking(Object view) {
        Map<String, Object> m = handle(view, "بطاقة_ورشة_عمل_زجاجية",
                "بدل_حجز_ورشة");
        long total = (long) m.get("total");
        long taken = (long) m.get("taken");
        if (Boolean.TRUE.equals(m.get("booked"))) {
            m.put("booked", false);
            m.put("taken", Math.max(0L, taken - 1));
        } else if (taken < total) {
            m.put("booked", true);
            m.put("taken", taken + 1);
        } else throw new RuntimeException("مقاعد الورشة اكتملت");
        redraw(m);
        fire(m, m.get("booked"));
        return m.get("booked");
    }
    public static Object workshopSeatsOf(Object view) {
        return ((Map<?, ?>) workshopValue(view)).get("باقية");
    }

    private static Map<String, Object> hallValueOf(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("سعة", m.get("capacity"));
        out.put("ساعات", m.get("hours"));
        out.put("سعر_ساعة", m.get("price"));
        out.put("إجمالي", hallBookingTotal(m.get("hours"),
                m.get("price")));
        out.put("صورة", m.get("image"));
        out.put("مؤكدة", m.get("confirmed"));
        return out;
    }
    public static Object glassHallBookingCard(ViewGroup parent,
                                              Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 4, 5, "بطاقة_حجز_قاعة_زجاجية");
        int capacity = (int) num(a[1]);
        double hours = num(a[2]), price = num(a[3]);
        if (capacity <= 0) throw new RuntimeException(
                "سعة القاعة لازم تكون موجبة");
        if (hours <= 0 || hours > 24) throw new RuntimeException(
                "ساعات حجز القاعة لازم 1..24");
        if (price < 0) throw new RuntimeException(
                "سعر ساعة القاعة ماينفعش يكون سالباً");
        LinearLayout box = card(parent, true,
                "بطاقة_حجز_قاعة_زجاجية", "home", text(a[0]));
        Map<String, Object> m = state(box);
        m.put("name", text(a[0]));
        m.put("capacity", (long) capacity);
        m.put("hours", norm(hours));
        m.put("price", norm(price));
        m.put("image", a.length > 4 ? text(a[4]) : "");
        m.put("confirmed", false);
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            assetImage(content, text(m.get("image")));
            Map<String, Object> value = hallValueOf(m);
            infoLine(content, "سعة " + text(value.get("سعة"))
                    + " — " + text(value.get("ساعات")) + " ساعة — "
                    + "الإجمالي " + text(value.get("إجمالي")) + " ج.م");
            boolean confirmed = Boolean.TRUE.equals(m.get("confirmed"));
            actionButton(content,
                    confirmed ? "إلغاء التأكيد" : "أكد الحجز",
                    !confirmed, () -> toggleHallConfirm(box));
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    public static Object hallBookingValue(Object view) {
        return hallValueOf(handle(view, "بطاقة_حجز_قاعة_زجاجية",
                "قيمة_حجز_قاعة"));
    }
    public static Object toggleHallConfirm(Object view) {
        Map<String, Object> m = handle(view, "بطاقة_حجز_قاعة_زجاجية",
                "بدل_تأكيد_قاعة");
        m.put("confirmed", !Boolean.TRUE.equals(m.get("confirmed")));
        redraw(m);
        fire(m, m.get("confirmed"));
        return m.get("confirmed");
    }
    public static Object hallTotalOf(Object view) {
        return ((Map<?, ?>) hallBookingValue(view)).get("إجمالي");
    }

    public static Object homeMaintenanceBoard(ViewGroup parent,
                                              Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "لوحة_صيانة_منزلية");
        return board(parent, args, "لوحة_صيانة_منزلية", "home",
                "صيانة البيت", validateMaintenance(a[0]),
                item -> Boolean.TRUE.equals(item.get("مستحقة"))
                        ? "مستحقة دلوقتي"
                        : "باقي " + text(item.get("باقي_أيام")) + " يوم",
                item -> {
                    item.put("مر_أيام", 0L);
                    item.put("مستحقة", false);
                    item.put("باقي_أيام", item.get("كل_أيام"));
                },
                "اضغط البند بعد ما تخلص صيانته");
    }
    public static Object maintenanceValue(Object view) {
        return copyMaps(boardItems(view, "لوحة_صيانة_منزلية",
                "قيمة_صيانة_منزلية"));
    }
    public static Object completeMaintenance(Object view, Object name) {
        Map<String, Object> m = handle(view, "لوحة_صيانة_منزلية",
                "أكمل_صيانة_منزلية");
        List<Map<String, Object>> items =
                boardItems(view, "لوحة_صيانة_منزلية",
                        "أكمل_صيانة_منزلية");
        int idx = indexOf(titlesOf(items, "اسم"), name, "بند صيانة");
        Map<String, Object> item = items.get(idx);
        if (num(item.get("مر_أيام")) != 0) {
            item.put("مر_أيام", 0L);
            item.put("مستحقة", false);
            item.put("باقي_أيام", item.get("كل_أيام"));
            redraw(m);
            fire(m, copyMaps(items));
        }
        return copyMaps(items);
    }
    public static Object maintenanceDueOf(Object view) {
        long count = 0;
        for (Map<String, Object> item
                : boardItems(view, "لوحة_صيانة_منزلية",
                        "عدد_صيانة_مستحقة"))
            if (Boolean.TRUE.equals(item.get("مستحقة"))) count++;
        return count;
    }

    private static Map<String, Object> savingValueOf(
            Map<String, Object> m) {
        double goal = num(m.get("goal")), saved = num(m.get("saved"));
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("هدف", m.get("goal"));
        out.put("أسابيع", m.get("weeks"));
        out.put("مدخر", m.get("saved"));
        out.put("متبقي", round2(Math.max(0, goal - saved)));
        out.put("أسبوعي_مطلوب",
                weeklySavingNeeded(goal, saved, m.get("weeks")));
        out.put("نسبة", habitMonthPercent(saved, goal));
        return out;
    }
    public static Object weeklySavingPlan(ViewGroup parent,
                                          Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 3, 4, "مخطط_ادخار_أسبوعي");
        double goal = num(a[1]);
        int weeks = (int) num(a[2]);
        if (goal <= 0) throw new RuntimeException(
                "هدف الادخار لازم يكون موجباً");
        if (weeks < 1 || weeks > 260) throw new RuntimeException(
                "أسابيع الادخار لازم 1..260");
        double saved = a.length > 3 ? num(a[3]) : 0;
        if (saved < 0 || saved > goal)
            throw new RuntimeException("المدخر مش صالح");
        LinearLayout box = card(parent, true, "مخطط_ادخار_أسبوعي",
                "calculate", text(a[0]));
        Map<String, Object> m = state(box);
        m.put("name", text(a[0]));
        m.put("goal", norm(goal));
        m.put("weeks", (long) weeks);
        m.put("saved", norm(saved));
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            Map<String, Object> value = savingValueOf(m);
            infoLine(content, "مدخر " + text(value.get("مدخر"))
                    + " من " + text(value.get("هدف")) + " — مطلوب "
                    + text(value.get("أسبوعي_مطلوب")) + " أسبوعياً");
            progress(content, num(value.get("نسبة")) / 100,
                    SahlUI.ACCENT);
            actionButton(content, "ضيف مبلغ الأسبوع", true,
                    () -> addWeeklySaving(box,
                            value.get("أسبوعي_مطلوب")));
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    public static Object weeklySavingValue(Object view) {
        return savingValueOf(handle(view, "مخطط_ادخار_أسبوعي",
                "قيمة_ادخار_أسبوعي"));
    }
    public static Object addWeeklySaving(Object view, Object amount) {
        Map<String, Object> m = handle(view, "مخطط_ادخار_أسبوعي",
                "ضف_ادخار_أسبوعي");
        double value = num(amount);
        if (value <= 0) throw new RuntimeException(
                "مبلغ الادخار لازم يكون موجباً");
        double goal = num(m.get("goal"));
        double next = Math.min(goal,
                num(round2(num(m.get("saved")) + value)));
        if (num(m.get("saved")) != next) {
            m.put("saved", norm(next));
            redraw(m);
            fire(m, savingValueOf(m));
        }
        return savingValueOf(m);
    }
    public static Object weeklySavingLeft(Object view) {
        return ((Map<?, ?>) weeklySavingValue(view)).get("متبقي");
    }

    @SuppressWarnings("unchecked")
    private static Map<String, Object> habitValueOf(
            Map<String, Object> m) {
        Set<Long> done = (Set<Long>) m.get("done");
        List<Object> sorted = new ArrayList<>(done);
        Collections.sort(sorted, (x, y) ->
                Long.compare((Long) x, (Long) y));
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("أيام_شهر", m.get("days"));
        out.put("منجزة", sorted);
        out.put("عدد", (long) done.size());
        out.put("نسبة", habitMonthPercent(done.size(), m.get("days")));
        return out;
    }
    public static Object monthlyHabitTracker(ViewGroup parent,
                                             Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 2, 3, "متتبع_عادات_شهرية");
        int days = (int) num(a[1]);
        if (days < 28 || days > 31) throw new RuntimeException(
                "أيام شهر العادات لازم 28..31");
        Set<Long> done = new LinkedHashSet<>();
        if (a.length > 2 && a[2] != null) {
            List<Object> raw = listOf(a[2]);
            if (raw == null) throw new RuntimeException(
                    "أيام العادات المنجزة لازم قائمة");
            for (Object v : raw) {
                int day = (int) num(v);
                if (day < 1 || day > days) throw new RuntimeException(
                        "يوم العادة لازم جوه الشهر");
                done.add((long) day);
            }
        }
        LinearLayout box = card(parent, true, "متتبع_عادات_شهرية",
                "check_circle", text(a[0]));
        Map<String, Object> m = state(box);
        m.put("name", text(a[0]));
        m.put("days", (long) days);
        m.put("done", done);
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            Context c = box.getContext();
            @SuppressWarnings("unchecked")
            Set<Long> current = (Set<Long>) m.get("done");
            for (int start = 1; start <= days; start += 7) {
                LinearLayout r = row(c);
                for (int day = start;
                        day < Math.min(start + 7, days + 1); day++) {
                    final int d = day;
                    TextView pill = pill(c, String.valueOf(day),
                            current.contains((long) day));
                    LinearLayout.LayoutParams lp = weight();
                    lp.setMarginEnd(dp(c, 4));
                    pill.setOnClickListener(v ->
                            toggleHabitDay(box, (long) d));
                    r.addView(pill, lp);
                }
                content.addView(r, SahlUI.lp(content, 4));
            }
            Map<String, Object> value = habitValueOf(m);
            infoLine(content, "منجز " + text(value.get("عدد"))
                    + " من " + text(value.get("أيام_شهر"))
                    + " — " + text(value.get("نسبة")) + "%");
            progress(content, num(value.get("نسبة")) / 100,
                    SahlUI.ACCENT);
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    public static Object habitMonthValue(Object view) {
        return habitValueOf(handle(view, "متتبع_عادات_شهرية",
                "قيمة_عادات_شهرية"));
    }
    @SuppressWarnings("unchecked")
    public static Object toggleHabitDay(Object view, Object dayValue) {
        Map<String, Object> m = handle(view, "متتبع_عادات_شهرية",
                "بدل_يوم_عادة_شهرية");
        int day = (int) num(dayValue);
        int days = (int) num(m.get("days"));
        if (day < 1 || day > days) throw new RuntimeException(
                "يوم العادة لازم جوه الشهر");
        Set<Long> done = (Set<Long>) m.get("done");
        if (done.contains((long) day)) done.remove((long) day);
        else done.add((long) day);
        redraw(m);
        Map<String, Object> out = habitValueOf(m);
        fire(m, out);
        return out;
    }
    public static Object habitMonthPercentOf(Object view) {
        return ((Map<?, ?>) habitMonthValue(view)).get("نسبة");
    }

    private static Map<String, Object> sleepValueOf(
            Map<String, Object> m) {
        List<Object> nights = listOf(m.get("nights"));
        long goalDays = 0;
        for (Object v : nights)
            if (num(v) >= num(m.get("goal"))) goalDays++;
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("هدف", m.get("goal"));
        out.put("ليالي", new ArrayList<>(nights));
        out.put("متوسط", sleepWeekAverage(nights));
        out.put("ليالي_هدف", goalDays);
        return out;
    }
    public static Object sleepWeekBoard(ViewGroup parent,
                                        Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "لوحة_نوم_أسبوعي");
        double goal = num(a[0]);
        if (goal <= 0 || goal > 16) throw new RuntimeException(
                "هدف النوم لازم 1..16 ساعة");
        List<Object> nights = new ArrayList<>();
        if (a.length > 1 && a[1] != null) {
            for (Object v : items(a[1], 7, 7, "لوحة_نوم_أسبوعي")) {
                double hours = num(v);
                if (hours < 0 || hours > 16)
                    throw new RuntimeException(
                            "ساعات النوم لازم 0..16");
                nights.add(norm(hours));
            }
        } else {
            for (int i = 0; i < 7; i++) nights.add(0L);
        }
        LinearLayout box = card(parent, true, "لوحة_نوم_أسبوعي",
                "schedule", "نوم الأسبوع");
        Map<String, Object> m = state(box);
        m.put("goal", norm(goal));
        m.put("nights", nights);
        m.put("__cb", cb[0]);
        String[] dayNames = {"سبت", "أحد", "اثنين", "ثلاثاء",
                             "أربعاء", "خميس", "جمعة"};
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            Context c = box.getContext();
            List<Object> current = listOf(m.get("nights"));
            for (int i = 0; i < 7; i++) {
                final int idx = i;
                LinearLayout r = row(c);
                r.setPadding(dp(c, 12), dp(c, 8), dp(c, 12), dp(c, 8));
                r.setBackground(bg(c, 0xB3FFFFFF, 18));
                r.addView(label(c, dayNames[i], 14f, SahlUI.TEXT,
                        true), weight());
                r.addView(label(c, text(current.get(i)) + " ساعة",
                        13f, SahlUI.TEXT_DIM, false));
                r.setClickable(true);
                r.setFocusable(true);
                r.setContentDescription(dayNames[i]);
                r.setOnClickListener(v -> setSleepNight(box,
                        (long) idx, norm(Math.min(16,
                                num(current.get(idx)) + 0.5))));
                content.addView(r, SahlUI.lp(content, 4));
            }
            Map<String, Object> value = sleepValueOf(m);
            infoLine(content, "المتوسط " + text(value.get("متوسط"))
                    + " ساعة — ليالي الهدف "
                    + text(value.get("ليالي_هدف")));
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    public static Object sleepWeekValue(Object view) {
        return sleepValueOf(handle(view, "لوحة_نوم_أسبوعي",
                "قيمة_نوم_أسبوعي"));
    }
    public static Object setSleepNight(Object view, Object day,
                                       Object hoursValue) {
        Map<String, Object> m = handle(view, "لوحة_نوم_أسبوعي",
                "عين_ليلة_نوم");
        int idx = Math.max(0, Math.min(6, (int) num(day)));
        double hours = num(hoursValue);
        if (hours < 0 || hours > 16) throw new RuntimeException(
                "ساعات النوم لازم 0..16");
        List<Object> nights = listOf(m.get("nights"));
        if (num(nights.get(idx)) != hours) {
            nights.set(idx, norm(hours));
            redraw(m);
            fire(m, sleepValueOf(m));
        }
        return sleepValueOf(m);
    }
    public static Object sleepWeekAverageOf(Object view) {
        return ((Map<?, ?>) sleepWeekValue(view)).get("متوسط");
    }

    private static Map<String, Object> trainValueOf(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("من", m.get("from_city"));
        out.put("إلى", m.get("to_city"));
        out.put("سعر", m.get("price"));
        out.put("مقاعد", m.get("seats"));
        out.put("إجمالي", trainTicketTotal(m.get("price"),
                m.get("seats")));
        out.put("صورة", m.get("image"));
        out.put("محجوزة", m.get("booked"));
        return out;
    }
    public static Object glassTrainTicketCard(ViewGroup parent,
                                              Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 3, 5, "بطاقة_تذكرة_قطار_زجاجية");
        double price = num(a[2]);
        if (price < 0) throw new RuntimeException(
                "سعر تذكرة القطار ماينفعش يكون سالباً");
        int seats = a.length > 3 ? (int) num(a[3]) : 1;
        if (seats < 1 || seats > 10) throw new RuntimeException(
                "مقاعد القطار لازم 1..10");
        LinearLayout box = card(parent, true,
                "بطاقة_تذكرة_قطار_زجاجية", "location_on",
                text(a[0]) + " إلى " + text(a[1]));
        Map<String, Object> m = state(box);
        m.put("from_city", text(a[0]));
        m.put("to_city", text(a[1]));
        m.put("price", norm(price));
        m.put("seats", (long) seats);
        m.put("image", a.length > 4 ? text(a[4]) : "");
        m.put("booked", false);
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            assetImage(content, text(m.get("image")));
            Map<String, Object> value = trainValueOf(m);
            infoLine(content, text(value.get("مقاعد"))
                    + " مقعد — الإجمالي " + text(value.get("إجمالي"))
                    + " ج.م");
            boolean booked = Boolean.TRUE.equals(m.get("booked"));
            actionButton(content,
                    booked ? "إلغاء الحجز" : "احجز التذكرة",
                    !booked, () -> toggleTrainBooking(box));
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    public static Object trainTicketValue(Object view) {
        return trainValueOf(handle(view, "بطاقة_تذكرة_قطار_زجاجية",
                "قيمة_تذكرة_قطار"));
    }
    public static Object toggleTrainBooking(Object view) {
        Map<String, Object> m = handle(view,
                "بطاقة_تذكرة_قطار_زجاجية", "بدل_حجز_قطار");
        m.put("booked", !Boolean.TRUE.equals(m.get("booked")));
        redraw(m);
        fire(m, m.get("booked"));
        return m.get("booked");
    }
    public static Object trainTotalOf(Object view) {
        return ((Map<?, ?>) trainTicketValue(view)).get("إجمالي");
    }

    public static Object examReviewList(ViewGroup parent,
                                        Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "قائمة_مراجعة_امتحان");
        return board(parent, args, "قائمة_مراجعة_امتحان",
                "check_circle", "مراجعة الامتحان",
                validateExamReview(a[0]),
                item -> Boolean.TRUE.equals(item.get("تم"))
                        ? "تمت" : "لسه",
                item -> item.put("تم",
                        !Boolean.TRUE.equals(item.get("تم"))),
                "اضغط العنصر عشان تعلم تم");
    }
    public static Object examReviewValue(Object view) {
        return copyMaps(boardItems(view, "قائمة_مراجعة_امتحان",
                "قيمة_مراجعة_امتحان"));
    }
    public static Object toggleExamReviewDone(Object view,
                                              Object name) {
        Map<String, Object> m = handle(view, "قائمة_مراجعة_امتحان",
                "بدل_تم_مراجعة");
        List<Map<String, Object>> items =
                boardItems(view, "قائمة_مراجعة_امتحان",
                        "بدل_تم_مراجعة");
        int idx = indexOf(titlesOf(items, "اسم"), name,
                "عنصر مراجعة");
        Map<String, Object> item = items.get(idx);
        item.put("تم", !Boolean.TRUE.equals(item.get("تم")));
        redraw(m);
        List<Map<String, Object>> out = copyMaps(items);
        fire(m, out);
        return out;
    }
    public static Object examReviewDoneCount(Object view) {
        long count = 0;
        for (Map<String, Object> item
                : boardItems(view, "قائمة_مراجعة_امتحان",
                        "عدد_تم_مراجعة"))
            if (Boolean.TRUE.equals(item.get("تم"))) count++;
        return count;
    }
    public static Object examReviewPercentOf(Object view) {
        List<Map<String, Object>> items =
                boardItems(view, "قائمة_مراجعة_امتحان",
                        "نسبة_مراجعة_قائمة");
        long done = 0;
        for (Map<String, Object> item : items)
            if (Boolean.TRUE.equals(item.get("تم"))) done++;
        return examReviewPercent(done, items.size());
    }

    public static Object subjectGradesBoard(ViewGroup parent,
                                            Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "لوحة_درجات_مواد");
        List<Map<String, Object>> items = validateGrades(a[0]);
        Object result = board(parent, args, "لوحة_درجات_مواد",
                "edit", "درجات المواد", items,
                item -> text(item.get("درجة")) + " / 100",
                item -> item.put("درجة", norm(Math.min(100,
                        num(item.get("درجة")) + 5))),
                "اضغط المادة عشان تزود 5 درجات");
        return result;
    }
    public static Object gradesValue(Object view) {
        return copyMaps(boardItems(view, "لوحة_درجات_مواد",
                "قيمة_درجات_مواد"));
    }
    public static Object setSubjectGrade(Object view, Object name,
                                         Object gradeValue) {
        Map<String, Object> m = handle(view, "لوحة_درجات_مواد",
                "عين_درجة_مادة");
        double grade = num(gradeValue);
        if (grade < 0 || grade > 100)
            throw new RuntimeException("درجة المادة لازم 0..100");
        List<Map<String, Object>> items =
                boardItems(view, "لوحة_درجات_مواد", "عين_درجة_مادة");
        int idx = indexOf(titlesOf(items, "اسم"), name, "مادة");
        Map<String, Object> item = items.get(idx);
        if (num(item.get("درجة")) != grade) {
            item.put("درجة", norm(grade));
            redraw(m);
            fire(m, copyMaps(items));
        }
        return copyMaps(items);
    }
    public static Object gradesAverageOf(Object view) {
        return subjectGradesAverage(boardItems(view,
                "لوحة_درجات_مواد", "متوسط_درجات_لوحة"));
    }

    private static Map<String, Object> bundleValueOf(
            Map<String, Object> m) {
        double total = num(m.get("total")), used = num(m.get("used"));
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("كلية", m.get("total"));
        out.put("مستخدمة", m.get("used"));
        out.put("باقية", internetBundleLeft(total, used));
        out.put("نسبة_مستخدمة", habitMonthPercent(used, total));
        out.put("سعر", m.get("price"));
        out.put("سعر_جيجا", total == 0 ? 0L
                : round2(num(m.get("price")) / total));
        return out;
    }
    public static Object glassInternetBundleCard(ViewGroup parent,
                                                 Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 3, 4, "بطاقة_باقة_انترنت_زجاجية");
        double total = num(a[1]), used = num(a[2]);
        if (total <= 0 || used < 0 || used > total)
            throw new RuntimeException("جيجا باقة الانترنت مش صالحة");
        double price = a.length > 3 ? num(a[3]) : 0;
        if (price < 0) throw new RuntimeException(
                "سعر الباقة ماينفعش يكون سالباً");
        LinearLayout box = card(parent, true,
                "بطاقة_باقة_انترنت_زجاجية", "bolt", text(a[0]));
        Map<String, Object> m = state(box);
        m.put("name", text(a[0]));
        m.put("total", norm(total));
        m.put("used", norm(used));
        m.put("price", norm(price));
        m.put("__cb", cb[0]);
        Runnable redraw = () -> {
            LinearLayout content = content(m);
            content.removeAllViews();
            Map<String, Object> value = bundleValueOf(m);
            infoLine(content, "باقي " + text(value.get("باقية"))
                    + " جيجا من " + text(value.get("كلية"))
                    + " — سعر الجيجا " + text(value.get("سعر_جيجا"))
                    + " ج.م");
            progress(content, num(value.get("نسبة_مستخدمة")) / 100,
                    SahlUI.ACCENT);
            actionButton(content, "استهلك جيجا", true,
                    () -> useBundleGb(box, 1L));
        };
        m.put("__redraw", redraw);
        redraw.run();
        return box;
    }
    public static Object internetBundleValue(Object view) {
        return bundleValueOf(handle(view, "بطاقة_باقة_انترنت_زجاجية",
                "قيمة_باقة_انترنت"));
    }
    public static Object useBundleGb(Object view, Object amount) {
        Map<String, Object> m = handle(view,
                "بطاقة_باقة_انترنت_زجاجية", "استهلك_جيجا_باقة");
        double value = num(amount);
        if (value <= 0) throw new RuntimeException(
                "الجيجا المستهلكة لازم تكون موجبة");
        double next = Math.min(num(m.get("total")),
                num(round2(num(m.get("used")) + value)));
        if (num(m.get("used")) != next) {
            m.put("used", norm(next));
            redraw(m);
            fire(m, bundleValueOf(m));
        }
        return bundleValueOf(m);
    }
    public static Object bundleLeftOf(Object view) {
        return ((Map<?, ?>) internetBundleValue(view)).get("باقية");
    }
}
