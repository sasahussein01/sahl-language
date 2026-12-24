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
 * موجة V — أندرويد وتصميم: رسوم موجات كثافة وحلقات متحدة
 * وأعمدة مرآة وخط درجي (Canvas)، منتقيات صعوبة وعائلة خط
 * ودقة عرض ومعدل إطارات، حقل رابط موقع وحقل قوة كلمة سر،
 * وبطاقات زجاجية كتاب مكتبة وموعد عيادة ومحصول مزرعة
 * وإصلاح ورشة وتذكرة متحف واشتراك نادٍ. نفس دلالات
 * wave_v.py.
 * حدود: البطاقات حالة وحسابات محلية من بيانات معطاة، مش
 * مكتبة ولا عيادة ولا مزرعة ولا ورشة ولا متحف ولا نادٍ
 * حقيقي؛ حقل قوة كلمة السر بيقيس الصيغة بس ومابيرجعش
 * النص الخام، ومش مصادقة ولا تخزين آمن؛ عائلة الخط
 * اختيار اسم وسلسلة احتياطية مش تنزيل خطوط؛ الدقة ومعدل
 * الإطارات قيم معلنة مش تغيير للشاشة؛ الزجاج تدرج شفاف
 * بلمعة وحدود، والضبابية الحقيقية في زجاج_سائل (موجة 13)
 * على API 31+.
 */
public final class SahlWaveV {
    private SahlWaveV() {}

    private static final int[] PALETTE = {
        0xFF256B57, 0xFF4E8A74, 0xFF8A6D3B,
        0xFF2C6E7F, 0xFF7FB894, 0xFFB08968,
        0xFF5B7A6F, 0xFF9C7B54};
    private static final String[][] DIFFICULTIES = {
        {"سهل", "سهل", "1"}, {"متوسط", "متوسط", "1.5"},
        {"صعب", "صعب", "2"}, {"خبير", "خبير", "3"}};
    private static final String[][] FONT_FAMILIES = {
        {"plex", "بليكس عربي",
         "IBM Plex Sans Arabic, Noto Sans Arabic, sans-serif"},
        {"rounded", "مستدير هادي",
         "Nunito, Noto Sans Arabic, sans-serif"},
        {"serif", "كلاسيكي",
         "Noto Naskh Arabic, Georgia, serif"},
        {"mono", "أحادي للكود", "JetBrains Mono, monospace"}};
    private static final String[][] RESOLUTIONS = {
        {"720p", "720p", "1280", "720"},
        {"1080p", "1080p", "1920", "1080"},
        {"1440p", "1440p", "2560", "1440"},
        {"4k", "4K", "3840", "2160"}};
    private static final String[][] FRAME_RATES = {
        {"24", "24 إطاراً"}, {"30", "30 إطاراً"},
        {"60", "60 إطاراً"}, {"120", "120 إطاراً"}};

    private static int dp(Context c, float v) { return SahlUI.dp(c, v); }
    private static String text(Object v) { return SahlRT.text(v); }
    private static double num(Object v) {
        if (v instanceof Number) return SahlRT.num(v);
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
    private static Object round2(double v) {
        return norm(Math.floor(v * 100 + 0.5) / 100);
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
            Object values = copied.get("قيم");
            if (values instanceof List)
                copied.put("قيم", new ArrayList<>((List<?>) values));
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

    // ---------------- دوال نقية (مفسر = Java بالحرف) ----------------
    public static Object densityPeakRatio(Object valuesRaw) {
        List<Object> values = listOf(valuesRaw);
        if (values == null || values.isEmpty()) return 0L;
        double total = 0, peak = 0;
        for (Object v : values) {
            double amount = Math.max(0, num(v));
            total += amount;
            peak = Math.max(peak, amount);
        }
        double mean = total / values.size();
        if (mean <= 0) return 0L;
        return round2(peak / mean);
    }
    public static Object ringPercent(Object value, Object target) {
        double goal = num(target);
        if (goal <= 0) return 0L;
        return round1(Math.max(0, Math.min(100,
                num(value) / goal * 100)));
    }
    public static Object mirrorDiff(Object right, Object left) {
        return round1(num(right) - num(left));
    }
    public static Object stepJump(Object previous, Object current) {
        return round1(num(current) - num(previous));
    }
    public static Object difficultyFactor(Object level) {
        String wanted = text(level).trim();
        for (String[] row : DIFFICULTIES)
            if (row[0].equals(wanted))
                return norm(Double.parseDouble(row[2]));
        return 0L;
    }
    public static Object fontFallback(Object family) {
        String wanted = text(family).trim();
        for (String[] row : FONT_FAMILIES)
            if (row[0].equals(wanted)) return row[2];
        return "";
    }
    public static Object resolutionSize(Object code) {
        String wanted = text(code).trim().toLowerCase();
        Map<String, Object> out = new LinkedHashMap<>();
        for (String[] row : RESOLUTIONS) {
            if (row[0].equals(wanted)) {
                out.put("رمز", row[0]);
                out.put("عرض", (long) Integer.parseInt(row[2]));
                out.put("ارتفاع", (long) Integer.parseInt(row[3]));
                return out;
            }
        }
        out.put("رمز", "");
        out.put("عرض", 0L);
        out.put("ارتفاع", 0L);
        return out;
    }
    public static Object resolutionMegapixels(Object code) {
        @SuppressWarnings("unchecked")
        Map<String, Object> size =
                (Map<String, Object>) resolutionSize(code);
        return round2(num(size.get("عرض"))
                * num(size.get("ارتفاع")) / 1000000);
    }
    public static Object frameMs(Object fps) {
        double rate = num(fps);
        if (rate <= 0) return 0L;
        return round2(1000 / rate);
    }
    public static Object normalizeUrl(Object value) {
        String raw = text(value).trim();
        if (raw.isEmpty() || raw.matches(".*\\s.*")) return "";
        String lowered = raw.toLowerCase();
        String rest;
        if (lowered.startsWith("https://")) rest = raw.substring(8);
        else if (lowered.startsWith("http://")) rest = raw.substring(7);
        else if (raw.contains("://")) return "";
        else rest = raw;
        int slash = rest.indexOf('/');
        String host = (slash < 0 ? rest : rest.substring(0, slash))
                .toLowerCase();
        String tail = slash < 0 ? "" : rest.substring(slash);
        if (!host.matches("[a-z0-9]([a-z0-9\\-]*[a-z0-9])?"
                + "(\\.[a-z0-9]([a-z0-9\\-]*[a-z0-9])?)+"))
            return "";
        return "https://" + host + tail;
    }
    public static Object isValidUrl(Object value) {
        return !text(normalizeUrl(value)).isEmpty();
    }
    public static Object urlHost(Object value) {
        String clean = text(normalizeUrl(value));
        if (clean.isEmpty()) return "";
        return clean.substring(8).split("/")[0];
    }
    public static Object passwordPoints(Object password) {
        String secret = text(password);
        double points = Math.min(secret.length(), 16) / 16.0 * 40;
        boolean lower = false, upper = false, digit = false;
        boolean symbol = false;
        for (int i = 0; i < secret.length(); i++) {
            char ch = secret.charAt(i);
            if (Character.isLowerCase(ch)) lower = true;
            else if (Character.isUpperCase(ch)) upper = true;
            else if (Character.isDigit(ch)) digit = true;
            else if (!Character.isWhitespace(ch)) symbol = true;
        }
        if (lower) points += 15;
        if (upper) points += 15;
        if (digit) points += 15;
        if (symbol) points += 15;
        return (long) Math.floor(Math.min(100, points) + 0.5);
    }
    public static Object passwordLevel(Object password) {
        long points = (long) num(passwordPoints(password));
        if (points >= 85) return "ممتازة";
        if (points >= 65) return "قوية";
        if (points >= 40) return "متوسطة";
        return "ضعيفة";
    }
    public static Object lateBookFine(Object days) {
        return norm(Math.max(0, num(days)) * 5);
    }
    public static Object queueWaitMinutes(Object queue) {
        return queueWaitMinutes(queue, 10L);
    }
    public static Object queueWaitMinutes(Object queue, Object per) {
        double before = Math.max(0, num(queue) - 1);
        return round1(before * Math.max(0, num(per)));
    }
    public static Object irrigationLiters(Object area, Object moisture) {
        double gap = Math.max(0, 70 - num(moisture));
        return norm(Math.floor(
                Math.max(0, num(area)) * gap / 70 * 4200 + 0.5));
    }
    public static Object museumGroupDiscount(Object visitors) {
        double count = num(visitors);
        if (count >= 10) return 20L;
        if (count >= 5) return 10L;
        return 0L;
    }
    public static Object gymRenewalNeeded(Object remaining,
                                          Object total) {
        double whole = num(total);
        if (whole <= 0) return false;
        return num(remaining) / whole <= 0.2;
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
    public static Object androidVComponents() {
        return new ArrayList<>(Arrays.asList(
                "رسم_موجات_كثافة", "رسم_حلقات_متحدة",
                "رسم_أعمدة_مرآة", "رسم_خط_درجي",
                "منتقي_مستوى_صعوبة", "منتقي_عائلة_خط",
                "منتقي_دقة_عرض", "منتقي_معدل_إطارات",
                "حقل_رابط_موقع", "حقل_قوة_كلمة_سر",
                "بطاقة_كتاب_مكتبة", "بطاقة_موعد_عيادة",
                "بطاقة_محصول_مزرعة", "بطاقة_إصلاح_ورشة",
                "بطاقة_تذكرة_متحف", "بطاقة_اشتراك_نادي"));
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
    private static List<Map<String, Object>> rows(
            Object value, int lo, int hi, String label,
            String[][] fields) {
        List<Map<String, Object>> out = new ArrayList<>();
        List<String> titles = new ArrayList<>();
        for (Object item : items(value, lo, hi, label)) {
            String title;
            double[] nums = new double[fields.length];
            Map<String, Object> m = mapOf(item);
            List<Object> pair = listOf(item);
            if (m != null) {
                title = text(getAny(m, "عنوان", "title"));
                for (int i = 0; i < fields.length; i++)
                    nums[i] = num(getAny(m, fields[i][0], fields[i][1]));
            } else if (pair != null
                    && pair.size() >= 1 + fields.length) {
                title = text(pair.get(0));
                for (int i = 0; i < fields.length; i++)
                    nums[i] = num(pair.get(i + 1));
            } else {
                StringBuilder names = new StringBuilder();
                for (String[] field : fields) {
                    if (names.length() > 0) names.append("، ");
                    names.append(field[0]);
                }
                throw new RuntimeException("عنصر " + label
                        + " لازم {عنوان، " + names + "}");
            }
            if (title.isEmpty() || titles.contains(title))
                throw new RuntimeException("عنصر " + label
                        + " من غير عنوان أو عنوانه مكرر");
            titles.add(title);
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("عنوان", title);
            for (int i = 0; i < fields.length; i++)
                o.put(fields[i][0], norm(nums[i]));
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateDensity(Object v) {
        List<Map<String, Object>> out = new ArrayList<>();
        List<String> titles = new ArrayList<>();
        for (Object item : items(v, 2, 6, "رسم_موجات_كثافة")) {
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
                        "عنصر رسم_موجات_كثافة لازم {عنوان، قيم}");
            }
            if (title.isEmpty() || titles.contains(title))
                throw new RuntimeException(
                        "عنصر رسم_موجات_كثافة من غير عنوان أو مكرر");
            List<Object> series = listOf(raw);
            if (series == null || series.size() < 3
                    || series.size() > 24)
                throw new RuntimeException(
                        "سلسلة رسم_موجات_كثافة من 3 لـ24 قيمة");
            List<Object> values = new ArrayList<>();
            double total = 0, peak = 0;
            for (Object entry : series) {
                double amount = num(entry);
                if (amount < 0)
                    throw new RuntimeException(
                            "قيم رسم_موجات_كثافة ماينفعش تكون سالبة");
                values.add(norm(amount));
                total += amount;
                peak = Math.max(peak, amount);
            }
            titles.add(title);
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("عنوان", title);
            o.put("قيم", values);
            o.put("مجموع", norm(total));
            o.put("متوسط", round1(total / values.size()));
            o.put("قمة", norm(peak));
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateRings(Object v) {
        List<Map<String, Object>> out = rows(v, 2, 6,
                "رسم_حلقات_متحدة",
                new String[][]{{"قيمة", "value"}, {"هدف", "target"}});
        for (Map<String, Object> r : out) {
            if (num(r.get("قيمة")) < 0 || num(r.get("هدف")) <= 0)
                throw new RuntimeException(
                        "رسم_حلقات_متحدة القيمة مش سالبة والهدف موجب");
            r.put("نسبة", ringPercent(r.get("قيمة"), r.get("هدف")));
        }
        return out;
    }
    private static List<Map<String, Object>> validateMirror(Object v) {
        List<Map<String, Object>> out = rows(v, 2, 8,
                "رسم_أعمدة_مرآة",
                new String[][]{{"يمين", "right"}, {"شمال", "left"}});
        for (Map<String, Object> r : out) {
            if (num(r.get("يمين")) < 0 || num(r.get("شمال")) < 0)
                throw new RuntimeException(
                        "قيم رسم_أعمدة_مرآة ماينفعش تكون سالبة");
            r.put("فرق", mirrorDiff(r.get("يمين"), r.get("شمال")));
            r.put("مجموع", norm(num(r.get("يمين"))
                    + num(r.get("شمال"))));
        }
        return out;
    }
    private static List<Map<String, Object>> validateStep(Object v) {
        List<Map<String, Object>> out = rows(v, 2, 12,
                "رسم_خط_درجي", new String[][]{{"قيمة", "value"}});
        Double previous = null;
        for (Map<String, Object> r : out) {
            r.put("تغير", previous == null ? 0L
                    : stepJump(previous, r.get("قيمة")));
            previous = num(r.get("قيمة"));
        }
        return out;
    }

    // ---------------- رسوم Canvas ----------------
    private static final class ChartVView extends View {
        private final Map<String, Object> m;
        private final String kind;
        ChartVView(Context c, Map<String, Object> state, String kind) {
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
            List<Map<String, Object>> rows =
                    (List<Map<String, Object>>) m.get("value");
            if (rows == null || rows.isEmpty()) return;
            float pad = dp(c, 14), w = getWidth() - pad * 2;
            float top = dp(c, 16), bottom = getHeight() - dp(c, 30);
            float height = Math.max(1, bottom - top);
            if ("كثافة".equals(kind)) {
                double peak = 0;
                for (Map<String, Object> r : rows)
                    peak = Math.max(peak, num(r.get("قمة")));
                if (peak == 0) peak = 1;
                float slot = height / rows.size();
                for (int i = 0; i < rows.size(); i++) {
                    Map<String, Object> r = rows.get(i);
                    List<Object> values =
                            (List<Object>) r.get("قيم");
                    float base = top + slot * (i + 1) - dp(c, 6);
                    float amp = slot * 1.35f;
                    Path path = new Path();
                    path.moveTo(pad, base);
                    for (int j = 0; j < values.size(); j++) {
                        float x = pad + w * j
                                / Math.max(1, values.size() - 1);
                        float y = base - (float) (amp
                                * num(values.get(j)) / peak);
                        if (j == 0) path.lineTo(x, y);
                        else {
                            float prevX = pad + w * (j - 1)
                                    / Math.max(1, values.size() - 1);
                            path.quadTo(prevX, y, x, y);
                        }
                    }
                    path.lineTo(pad + w, base);
                    path.close();
                    int color = PALETTE[i % PALETTE.length];
                    p.setStyle(Paint.Style.FILL);
                    p.setColor((color & 0x00FFFFFF) | 0x66000000);
                    canvas.drawPath(path, p);
                    p.setStyle(Paint.Style.STROKE);
                    p.setStrokeWidth(dp(c, 2.5f));
                    p.setColor(color);
                    canvas.drawPath(path, p);
                    p.setStyle(Paint.Style.FILL);
                    p.setColor(SahlUI.TEXT);
                    p.setTextSize(dp(c, 11.5f));
                    p.setTextAlign(Paint.Align.RIGHT);
                    canvas.drawText(text(r.get("عنوان")) + " · متوسط "
                            + text(r.get("متوسط")), pad + w,
                            base - slot + dp(c, 12), p);
                }
            } else if ("حلقات".equals(kind)) {
                float cx = pad + Math.min(w, height) / 2;
                float cy = top + height / 2;
                float outer = Math.min(w, height) / 2 - dp(c, 8);
                float ringGap = outer / rows.size();
                p.setStyle(Paint.Style.STROKE);
                p.setStrokeCap(Paint.Cap.ROUND);
                for (int i = 0; i < rows.size(); i++) {
                    Map<String, Object> r = rows.get(i);
                    float radius = outer - ringGap * i - ringGap / 2;
                    RectF oval = new RectF(cx - radius, cy - radius,
                            cx + radius, cy + radius);
                    p.setStrokeWidth(Math.max(dp(c, 7), ringGap * 0.58f));
                    p.setColor(0xFFDCEBE2);
                    canvas.drawArc(oval, 0, 360, false, p);
                    p.setColor(PALETTE[i % PALETTE.length]);
                    canvas.drawArc(oval, -90,
                            (float) (360 * num(r.get("نسبة")) / 100),
                            false, p);
                }
                p.setStyle(Paint.Style.FILL);
                float legendX = pad + Math.min(w, height) + dp(c, 18);
                float slot = height / rows.size();
                for (int i = 0; i < rows.size(); i++) {
                    Map<String, Object> r = rows.get(i);
                    float y = top + slot * i + slot / 2;
                    p.setColor(PALETTE[i % PALETTE.length]);
                    canvas.drawCircle(legendX, y, dp(c, 6), p);
                    p.setColor(SahlUI.TEXT);
                    p.setTextSize(dp(c, 12));
                    p.setTextAlign(Paint.Align.LEFT);
                    canvas.drawText(text(r.get("عنوان")) + " "
                            + text(r.get("نسبة")) + "%",
                            legendX + dp(c, 12), y + dp(c, 4), p);
                }
            } else if ("مرآة".equals(kind)) {
                double max = 0;
                for (Map<String, Object> r : rows)
                    max = Math.max(max, Math.max(num(r.get("يمين")),
                                                 num(r.get("شمال"))));
                if (max == 0) max = 1;
                float center = pad + w / 2;
                float half = w / 2 - dp(c, 34);
                float slot = height / rows.size();
                p.setStyle(Paint.Style.STROKE);
                p.setStrokeWidth(dp(c, 2));
                p.setColor(SahlUI.OUTLINE);
                canvas.drawLine(center, top, center, bottom, p);
                for (int i = 0; i < rows.size(); i++) {
                    Map<String, Object> r = rows.get(i);
                    float y = top + i * slot + slot * 0.24f;
                    float barH = slot * 0.44f;
                    float rightW = (float) (half
                            * num(r.get("يمين")) / max);
                    float leftW = (float) (half
                            * num(r.get("شمال")) / max);
                    p.setStyle(Paint.Style.FILL);
                    p.setColor(PALETTE[i % PALETTE.length]);
                    canvas.drawRoundRect(new RectF(center, y,
                            center + Math.max(dp(c, 5), rightW),
                            y + barH), dp(c, 7), dp(c, 7), p);
                    p.setColor(0xFFB08968);
                    canvas.drawRoundRect(new RectF(
                            center - Math.max(dp(c, 5), leftW), y,
                            center, y + barH), dp(c, 7), dp(c, 7), p);
                    p.setColor(SahlUI.TEXT);
                    p.setTextSize(dp(c, 11.5f));
                    p.setTextAlign(Paint.Align.CENTER);
                    canvas.drawText(text(r.get("عنوان")), center,
                            y - dp(c, 4), p);
                    p.setTextAlign(Paint.Align.LEFT);
                    canvas.drawText(text(r.get("يمين")),
                            center + rightW + dp(c, 6),
                            y + barH - dp(c, 3), p);
                    p.setTextAlign(Paint.Align.RIGHT);
                    canvas.drawText(text(r.get("شمال")),
                            center - leftW - dp(c, 6),
                            y + barH - dp(c, 3), p);
                }
            } else {
                double lo = Double.POSITIVE_INFINITY;
                double hi = Double.NEGATIVE_INFINITY;
                for (Map<String, Object> r : rows) {
                    lo = Math.min(lo, num(r.get("قيمة")));
                    hi = Math.max(hi, num(r.get("قيمة")));
                }
                if (hi == lo) hi = lo + 1;
                float slot = w / rows.size();
                Path path = new Path();
                for (int i = 0; i < rows.size(); i++) {
                    Map<String, Object> r = rows.get(i);
                    float x = pad + i * slot;
                    float y = bottom - (float) (height
                            * (num(r.get("قيمة")) - lo) / (hi - lo));
                    if (i == 0) path.moveTo(x, y);
                    else {
                        path.lineTo(x, y);
                    }
                    path.lineTo(x + slot, y);
                }
                p.setStyle(Paint.Style.STROKE);
                p.setStrokeWidth(dp(c, 3.5f));
                p.setStrokeJoin(Paint.Join.ROUND);
                p.setColor(PALETTE[0]);
                canvas.drawPath(path, p);
                for (int i = 0; i < rows.size(); i++) {
                    Map<String, Object> r = rows.get(i);
                    float x = pad + i * slot + slot / 2;
                    float y = bottom - (float) (height
                            * (num(r.get("قيمة")) - lo) / (hi - lo));
                    p.setStyle(Paint.Style.FILL);
                    p.setColor(PALETTE[i % PALETTE.length]);
                    canvas.drawCircle(x, y, dp(c, 6), p);
                    p.setColor(SahlUI.TEXT);
                    p.setTextSize(dp(c, 11.5f));
                    p.setTextAlign(Paint.Align.CENTER);
                    canvas.drawText(text(r.get("قيمة")), x,
                            y - dp(c, 12), p);
                    p.setColor(SahlUI.TEXT_DIM);
                    p.setTextSize(dp(c, 10.5f));
                    canvas.drawText(text(r.get("عنوان")), x,
                            bottom + dp(c, 18), p);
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
        ChartVView view = new ChartVView(parent.getContext(), m,
                                         drawKind);
        view.setContentDescription(title);
        box.addView(view, SahlUI.lp(box, 8));
        m.put("__redraw", (Runnable) view::invalidate);
        return box;
    }
    private interface ValidatorV {
        List<Map<String, Object>> validate(Object v);
    }
    private static Object titledChart(ViewGroup parent, Object[] args,
                                      String kind, String drawKind,
                                      String title,
                                      ValidatorV validator) {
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
    private static Object titledValue(Object view, String kind,
                                      String name) {
        return copyMaps((List<Map<String, Object>>) handle(
                view, kind, name).get("value"));
    }
    private static Object titledUpdate(Object view, Object value,
                                       String kind, String name,
                                       ValidatorV validator) {
        Map<String, Object> m = handle(view, kind, name);
        m.put("value", validator.validate(value));
        redraw(m);
        Object out = titledValue(view, kind, name);
        fire(m, out);
        return out;
    }
    @SuppressWarnings("unchecked")
    private static Object titledBest(Object view, String kind,
                                     String name, String key,
                                     boolean absolute) {
        List<Map<String, Object>> rows =
                (List<Map<String, Object>>) handle(view, kind, name)
                        .get("value");
        Map<String, Object> best = null;
        for (Map<String, Object> r : rows) {
            double score = absolute ? Math.abs(num(r.get(key)))
                    : num(r.get(key));
            double bestScore = best == null ? 0
                    : absolute ? Math.abs(num(best.get(key)))
                    : num(best.get(key));
            if (best == null || score > bestScore) best = r;
        }
        return copyMaps(Arrays.asList(best)).get(0);
    }
    public static Object densityRidges(ViewGroup parent,
                                       Object... args) {
        return titledChart(parent, args, "رسم_موجات_كثافة", "كثافة",
                "رسم موجات كثافة", SahlWaveV::validateDensity);
    }
    public static Object densityValue(Object view) {
        return titledValue(view, "رسم_موجات_كثافة",
                           "قيمة_موجات_كثافة");
    }
    public static Object updateDensity(Object view, Object value) {
        return titledUpdate(view, value, "رسم_موجات_كثافة",
                "حدث_موجات_كثافة", SahlWaveV::validateDensity);
    }
    public static Object densityStrongest(Object view) {
        return titledBest(view, "رسم_موجات_كثافة",
                          "أقوى_موجة_كثافة", "مجموع", false);
    }
    public static Object concentricRings(ViewGroup parent,
                                         Object... args) {
        return titledChart(parent, args, "رسم_حلقات_متحدة", "حلقات",
                "رسم حلقات متحدة", SahlWaveV::validateRings);
    }
    public static Object ringsValue(Object view) {
        return titledValue(view, "رسم_حلقات_متحدة", "قيمة_حلقات");
    }
    public static Object updateRings(Object view, Object value) {
        return titledUpdate(view, value, "رسم_حلقات_متحدة",
                "حدث_حلقات", SahlWaveV::validateRings);
    }
    public static Object ringsFullest(Object view) {
        return titledBest(view, "رسم_حلقات_متحدة", "أكمل_حلقة",
                          "نسبة", false);
    }
    public static Object mirrorBars(ViewGroup parent,
                                    Object... args) {
        return titledChart(parent, args, "رسم_أعمدة_مرآة", "مرآة",
                "رسم أعمدة مرآة", SahlWaveV::validateMirror);
    }
    public static Object mirrorValue(Object view) {
        return titledValue(view, "رسم_أعمدة_مرآة", "قيمة_مرآة");
    }
    public static Object updateMirror(Object view, Object value) {
        return titledUpdate(view, value, "رسم_أعمدة_مرآة",
                "حدث_مرآة", SahlWaveV::validateMirror);
    }
    public static Object mirrorBiggestDiff(Object view) {
        return titledBest(view, "رسم_أعمدة_مرآة", "أكبر_فرق_مرآة",
                          "فرق", true);
    }
    public static Object stepLine(ViewGroup parent, Object... args) {
        return titledChart(parent, args, "رسم_خط_درجي", "درجي",
                "رسم خط درجي", SahlWaveV::validateStep);
    }
    public static Object stepValue(Object view) {
        return titledValue(view, "رسم_خط_درجي", "قيمة_درجي");
    }
    public static Object updateStep(Object view, Object value) {
        return titledUpdate(view, value, "رسم_خط_درجي",
                "حدث_درجي", SahlWaveV::validateStep);
    }
    public static Object stepBiggestJump(Object view) {
        return titledBest(view, "رسم_خط_درجي", "أكبر_قفزة_درجية",
                          "تغير", true);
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
    public static Object difficultyPicker(ViewGroup parent,
                                          Object... args) {
        return picker(parent, args, "منتقي_مستوى_صعوبة", DIFFICULTIES,
                "متوسط", "bolt", "مستوى صعوبة مش معروف", 4);
    }
    public static Object difficultyValue(Object view) {
        return handle(view, "منتقي_مستوى_صعوبة",
                      "قيمة_مستوى_صعوبة").get("value");
    }
    public static Object setDifficulty(Object view, Object value) {
        return pickerSet(view, value, "منتقي_مستوى_صعوبة",
                DIFFICULTIES, "عين_مستوى_صعوبة",
                "مستوى صعوبة مش معروف");
    }
    public static Object difficultyPickerFactor(Object view) {
        return difficultyFactor(difficultyValue(view));
    }
    public static Object fontFamilyPicker(ViewGroup parent,
                                          Object... args) {
        return picker(parent, args, "منتقي_عائلة_خط", FONT_FAMILIES,
                "plex", "edit", "عائلة خط مش معروفة", 2);
    }
    public static Object fontFamilyValue(Object view) {
        return handle(view, "منتقي_عائلة_خط",
                      "قيمة_عائلة_خط").get("value");
    }
    public static Object setFontFamily(Object view, Object value) {
        return pickerSet(view, value, "منتقي_عائلة_خط",
                FONT_FAMILIES, "عين_عائلة_خط", "عائلة خط مش معروفة");
    }
    public static Object fontFamilyFallback(Object view) {
        return fontFallback(fontFamilyValue(view));
    }
    public static Object resolutionPicker(ViewGroup parent,
                                          Object... args) {
        return picker(parent, args, "منتقي_دقة_عرض", RESOLUTIONS,
                "1080p", "photo_library", "دقة عرض مش معروفة", 4);
    }
    public static Object resolutionValue(Object view) {
        return handle(view, "منتقي_دقة_عرض",
                      "قيمة_دقة_عرض").get("value");
    }
    public static Object setResolution(Object view, Object value) {
        return pickerSet(view, value, "منتقي_دقة_عرض", RESOLUTIONS,
                "عين_دقة_عرض", "دقة عرض مش معروفة");
    }
    public static Object resolutionPickerSize(Object view) {
        return resolutionSize(resolutionValue(view));
    }
    public static Object frameRatePicker(ViewGroup parent,
                                         Object... args) {
        return picker(parent, args, "منتقي_معدل_إطارات", FRAME_RATES,
                "60", "bolt", "معدل إطارات مش معروف", 4);
    }
    public static Object frameRateValue(Object view) {
        return handle(view, "منتقي_معدل_إطارات",
                      "قيمة_معدل_إطارات").get("value");
    }
    public static Object setFrameRate(Object view, Object value) {
        return pickerSet(view, value, "منتقي_معدل_إطارات",
                FRAME_RATES, "عين_معدل_إطارات",
                "معدل إطارات مش معروف");
    }
    public static Object frameRateMs(Object view) {
        return frameMs(frameRateValue(view));
    }

    private static EditText field(Context c, String hint, int inputType,
                                  String description) {
        EditText field = new EditText(c);
        field.setHint(hint);
        field.setSingleLine(true);
        field.setInputType(inputType);
        field.setTextSize(15f * SahlUI.FONT_SCALE);
        field.setTextColor(SahlUI.TEXT);
        field.setTypeface(SahlUI.font(false));
        field.setPadding(dp(c, 14), dp(c, 10), dp(c, 14), dp(c, 10));
        field.setBackground(bg(c, SahlUI.SURFACE_HIGH, 16));
        field.setContentDescription(description);
        return field;
    }
    public static Object urlInput(ViewGroup parent, Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "حقل_رابط_موقع");
        String raw = a.length > 1 ? text(a[1]) : "";
        String value = raw.isEmpty() ? "" : text(normalizeUrl(raw));
        if (!raw.isEmpty() && value.isEmpty())
            throw new RuntimeException(
                    "حقل_رابط_موقع رابط مش صالح «" + raw + "»");
        LinearLayout box = card(parent, false);
        Map<String, Object> m = state(box);
        m.put("__uis", "حقل_رابط_موقع");
        m.put("title", text(a[0]));
        m.put("value", value);
        m.put("__cb", cb[0]);
        head(box, "language", text(a[0]));
        Context c = parent.getContext();
        EditText field = field(c, "example.com",
                InputType.TYPE_CLASS_TEXT
                        | InputType.TYPE_TEXT_VARIATION_URI,
                text(a[0]));
        field.setText(value);
        box.addView(field, SahlUI.lp(box, 8));
        TextView status = label(c, "", 12.5f, SahlUI.TEXT_DIM, false);
        box.addView(status, SahlUI.lp(box, 4));
        Runnable refresh = () -> {
            String current = text(m.get("value"));
            status.setText(current.isEmpty()
                    ? "اكتب رابطاً زي example.com"
                    : "المضيف: " + text(urlHost(current)));
            if (!current.equals(field.getText().toString())
                    && !field.hasFocus())
                field.setText(current);
        };
        m.put("__redraw", refresh);
        field.addTextChangedListener(new TextWatcher() {
            @Override public void beforeTextChanged(CharSequence s,
                    int start, int count, int after) { }
            @Override public void onTextChanged(CharSequence s,
                    int start, int before, int count) { }
            @Override public void afterTextChanged(Editable s) {
                String typed = s.toString().trim();
                String next = typed.isEmpty() ? ""
                        : text(normalizeUrl(typed));
                status.setText(typed.isEmpty()
                        ? "اكتب رابطاً زي example.com"
                        : next.isEmpty() ? "الرابط مش صالح لسه"
                        : "المضيف: " + text(urlHost(next)));
                if (!next.equals(m.get("value"))) {
                    m.put("value", next);
                    fire(m, next);
                }
            }
        });
        refresh.run();
        return box;
    }
    public static Object urlValue(Object view) {
        return handle(view, "حقل_رابط_موقع",
                      "قيمة_رابط_موقع").get("value");
    }
    public static Object setUrl(Object view, Object valueRaw) {
        Map<String, Object> m = handle(view, "حقل_رابط_موقع",
                                       "عين_رابط_موقع");
        String raw = text(valueRaw);
        String next = raw.isEmpty() ? "" : text(normalizeUrl(raw));
        if (!raw.isEmpty() && next.isEmpty())
            throw new RuntimeException(
                    "عين_رابط_موقع رابط مش صالح «" + raw + "»");
        setValue(m, "value", next);
        return next;
    }
    public static Object urlValid(Object view) {
        return isValidUrl(urlValue(view));
    }
    public static Object urlPickerHost(Object view) {
        return urlHost(urlValue(view));
    }

    private static Map<String, Object> passwordValueMap(
            Map<String, Object> m) {
        // النص الخام مابيطلعش بره المكون: قوة ومقنع بس
        String secret = text(m.get("secret"));
        StringBuilder masked = new StringBuilder();
        for (int i = 0; i < secret.length(); i++) masked.append("•");
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("طول", (long) secret.length());
        out.put("نقاط", passwordPoints(secret));
        out.put("مستوى", passwordLevel(secret));
        out.put("مقنع", masked.toString());
        return out;
    }
    public static Object passwordStrengthInput(ViewGroup parent,
                                               Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "حقل_قوة_كلمة_سر");
        LinearLayout box = card(parent, false);
        Map<String, Object> m = state(box);
        m.put("__uis", "حقل_قوة_كلمة_سر");
        m.put("title", text(a[0]));
        m.put("secret", a.length > 1 ? text(a[1]) : "");
        m.put("__cb", cb[0]);
        head(box, "security", text(a[0]));
        Context c = parent.getContext();
        EditText field = field(c, "كلمة السر",
                InputType.TYPE_CLASS_TEXT
                        | InputType.TYPE_TEXT_VARIATION_PASSWORD,
                text(a[0]));
        field.setText(text(m.get("secret")));
        box.addView(field, SahlUI.lp(box, 8));
        LinearLayout dyn = dynamic(box);
        m.put("__redraw", (Runnable) () -> {
            dyn.removeAllViews();
            Map<String, Object> value = passwordValueMap(m);
            dyn.addView(label(c, "القوة: " + text(value.get("مستوى"))
                    + " · " + text(value.get("نقاط")) + " من 100",
                    13f, SahlUI.TEXT, true));
            progressInto(dyn, num(value.get("نقاط")) / 100);
            dyn.addView(label(c,
                    "قياس صيغة بس، مش مصادقة ولا تخزين",
                    12f, SahlUI.TEXT_DIM, false), SahlUI.lp(dyn, 4));
            if (!text(m.get("secret"))
                    .equals(field.getText().toString())
                    && !field.hasFocus())
                field.setText(text(m.get("secret")));
        });
        field.addTextChangedListener(new TextWatcher() {
            @Override public void beforeTextChanged(CharSequence s,
                    int start, int count, int after) { }
            @Override public void onTextChanged(CharSequence s,
                    int start, int before, int count) { }
            @Override public void afterTextChanged(Editable s) {
                String next = s.toString();
                if (!next.equals(m.get("secret"))) {
                    m.put("secret", next);
                    redraw(m);
                    fire(m, passwordValueMap(m));
                }
            }
        });
        redraw(m);
        return box;
    }
    public static Object passwordStrengthValue(Object view) {
        return passwordValueMap(handle(view, "حقل_قوة_كلمة_سر",
                                       "قيمة_قوة_كلمة_سر"));
    }
    public static Object setPasswordStrength(Object view,
                                             Object valueRaw) {
        Map<String, Object> m = handle(view, "حقل_قوة_كلمة_سر",
                                       "عين_قوة_كلمة_سر");
        String next = text(valueRaw);
        if (!next.equals(m.get("secret"))) {
            m.put("secret", next);
            redraw(m);
            fire(m, passwordValueMap(m));
        }
        return passwordValueMap(m);
    }
    public static Object passwordFieldPoints(Object view) {
        return passwordValueMap(handle(view, "حقل_قوة_كلمة_سر",
                "نقاط_حقل_كلمة_سر")).get("نقاط");
    }

    // ---------------- بطاقات زجاجية ----------------
    private interface DynBuilder {
        void build(LinearLayout dyn, Map<String, Object> m,
                   LinearLayout box);
    }
    private static Object glassCard(ViewGroup parent,
                                    Map<String, Object> m,
                                    DynBuilder builder) {
        LinearLayout box = card(parent, true);
        box.setTag(m);
        LinearLayout dyn = dynamic(box);
        m.put("__redraw", (Runnable) () -> {
            dyn.removeAllViews();
            builder.build(dyn, m, box);
        });
        redraw(m);
        return box;
    }
    private static void titleLine(LinearLayout dyn, String iconName,
                                  String title, String subtitle) {
        Context c = dyn.getContext();
        LinearLayout line = row(c);
        line.addView(icon(c, iconName, 22, SahlUI.ACCENT));
        LinearLayout texts = new LinearLayout(c);
        texts.setOrientation(LinearLayout.VERTICAL);
        texts.addView(label(c, title, 16f, SahlUI.TEXT, true));
        texts.addView(label(c, subtitle, 13f,
                            SahlUI.TEXT_DIM, false));
        LinearLayout.LayoutParams lp = weight();
        lp.setMarginStart(dp(c, 8));
        line.addView(texts, lp);
        dyn.addView(line, SahlUI.lp(dyn, 4));
    }

    private static Map<String, Object> bookValue(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("مؤلف", m.get("author"));
        out.put("صفحات", m.get("pages"));
        out.put("صورة", m.get("image"));
        out.put("مستعار", m.get("borrowed"));
        out.put("أيام", m.get("days"));
        return out;
    }
    public static Object glassLibraryBookCard(ViewGroup parent,
                                              Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 2, 5, "بطاقة_كتاب_مكتبة");
        long pages = a.length > 2 ? (long) num(a[2]) : 0;
        if (a.length > 2 && pages <= 0)
            throw new RuntimeException(
                    "عدد صفحات الكتاب لازم يكون موجباً");
        boolean borrowed = a.length > 4
                && Boolean.TRUE.equals(a[4]);
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("__uis", "بطاقة_كتاب_مكتبة");
        m.put("name", text(a[0]));
        m.put("author", text(a[1]));
        m.put("pages", pages);
        m.put("image", a.length > 3 ? text(a[3]) : "");
        m.put("borrowed", borrowed);
        m.put("days", borrowed ? 14L : 0L);
        m.put("__cb", cb[0]);
        return glassCard(parent, m, (dyn, state, box) -> {
            imageInto(dyn, state);
            boolean lent = Boolean.TRUE.equals(state.get("borrowed"));
            titleLine(dyn, "apps", text(state.get("name")),
                    text(state.get("author")) + "  ·  "
                            + text(state.get("pages")) + " صفحة");
            dyn.addView(label(dyn.getContext(),
                    lent ? "مستعار · باقي " + text(state.get("days"))
                            + " يوم"
                            : "متاح على الرف",
                    13.5f, SahlUI.ACCENT, true),
                    SahlUI.lp(dyn, 6));
            actionsInto(dyn,
                    new String[]{lent ? "رجع الكتاب" : "استعير",
                                 "مدد أسبوع"},
                    new boolean[]{true, false},
                    new PressAction[]{
                        () -> toggleBookBorrowed(box),
                        () -> extendBookLoan(box)});
        });
    }
    public static Object glassLibraryBookValue(Object view) {
        return bookValue(handle(view, "بطاقة_كتاب_مكتبة",
                                "قيمة_كتاب_مكتبة"));
    }
    public static Object toggleBookBorrowed(Object view) {
        Map<String, Object> m = handle(view, "بطاقة_كتاب_مكتبة",
                                       "بدل_استعارة_كتاب");
        boolean next = !Boolean.TRUE.equals(m.get("borrowed"));
        m.put("borrowed", next);
        m.put("days", next ? 14L : 0L);
        redraw(m);
        fire(m, next);
        return next;
    }
    public static Object extendBookLoan(Object view) {
        Map<String, Object> m = handle(view, "بطاقة_كتاب_مكتبة",
                                       "مدد_إعارة_كتاب");
        if (Boolean.TRUE.equals(m.get("borrowed"))) {
            m.put("days", (long) num(clamp(
                    num(m.get("days")) + 7, 0, 60)));
            redraw(m);
            fire(m, bookValue(m));
        }
        return bookValue(m);
    }

    private static Map<String, Object> clinicValue(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("طبيب", m.get("doctor"));
        out.put("وقت", m.get("time"));
        out.put("دور", m.get("queue"));
        out.put("قبل_دورك", Math.max(0L, (long) num(m.get("queue")) - 1));
        out.put("انتظار_دقائق", queueWaitMinutes(m.get("queue")));
        out.put("صورة", m.get("image"));
        out.put("مؤكد", m.get("confirmed"));
        return out;
    }
    public static Object glassClinicCard(ViewGroup parent,
                                         Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 4, 6, "بطاقة_موعد_عيادة");
        if (timeMinutes(a[2]) < 0)
            throw new RuntimeException(
                    "بطاقة_موعد_عيادة وقت بصيغة HH:MM");
        long queue = (long) num(a[3]);
        if (queue < 1)
            throw new RuntimeException(
                    "رقم دور العيادة لازم يبدأ من 1");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("__uis", "بطاقة_موعد_عيادة");
        m.put("name", text(a[0]));
        m.put("doctor", text(a[1]));
        m.put("time", text(a[2]));
        m.put("queue", queue);
        m.put("image", a.length > 4 ? text(a[4]) : "");
        m.put("confirmed", a.length > 5
                && Boolean.TRUE.equals(a[5]));
        m.put("__cb", cb[0]);
        return glassCard(parent, m, (dyn, state, box) -> {
            imageInto(dyn, state);
            Map<String, Object> value = clinicValue(state);
            boolean confirmed =
                    Boolean.TRUE.equals(state.get("confirmed"));
            titleLine(dyn, "schedule", text(state.get("name")),
                    text(state.get("doctor")) + "  ·  "
                            + text(state.get("time")));
            dyn.addView(label(dyn.getContext(),
                    "دورك " + text(value.get("دور")) + " · قبلك "
                            + text(value.get("قبل_دورك"))
                            + " · انتظار تقريبي "
                            + text(value.get("انتظار_دقائق")) + " دقيقة",
                    13.5f, SahlUI.TEXT, false), SahlUI.lp(dyn, 6));
            actionsInto(dyn,
                    new String[]{confirmed ? "الموعد مؤكد"
                                            : "أكد الموعد",
                                 "الدور قرب"},
                    new boolean[]{confirmed, true},
                    new PressAction[]{
                        () -> toggleClinicConfirmed(box),
                        () -> advanceClinicQueue(box)});
        });
    }
    public static Object glassClinicValue(Object view) {
        return clinicValue(handle(view, "بطاقة_موعد_عيادة",
                                  "قيمة_موعد_عيادة"));
    }
    public static Object toggleClinicConfirmed(Object view) {
        Map<String, Object> m = handle(view, "بطاقة_موعد_عيادة",
                                       "بدل_تأكيد_موعد");
        boolean next = !Boolean.TRUE.equals(m.get("confirmed"));
        m.put("confirmed", next);
        redraw(m);
        fire(m, next);
        return next;
    }
    public static Object advanceClinicQueue(Object view) {
        Map<String, Object> m = handle(view, "بطاقة_موعد_عيادة",
                                       "قدم_دور_عيادة");
        long queue = (long) num(m.get("queue"));
        if (queue > 1) {
            m.put("queue", queue - 1);
            redraw(m);
            fire(m, clinicValue(m));
        }
        return clinicValue(m);
    }

    private static String cropStatus(double moisture) {
        if (moisture < 30) return "جاف";
        if (moisture < 70) return "مناسب";
        return "رطب";
    }
    private static Map<String, Object> cropValue(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("مساحة_فدان", m.get("area"));
        out.put("رطوبة", m.get("moisture"));
        out.put("صورة", m.get("image"));
        out.put("حالة", cropStatus(num(m.get("moisture"))));
        out.put("ماء_ري_لتر", irrigationLiters(m.get("area"),
                                                m.get("moisture")));
        return out;
    }
    public static Object glassFarmCropCard(ViewGroup parent,
                                           Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 3, 4, "بطاقة_محصول_مزرعة");
        double area = num(a[1]);
        if (area <= 0)
            throw new RuntimeException(
                    "مساحة المحصول لازم تكون موجبة");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("__uis", "بطاقة_محصول_مزرعة");
        m.put("name", text(a[0]));
        m.put("area", norm(area));
        m.put("moisture", clamp(a[2], 0, 100));
        m.put("image", a.length > 3 ? text(a[3]) : "");
        m.put("__cb", cb[0]);
        return glassCard(parent, m, (dyn, state, box) -> {
            imageInto(dyn, state);
            Map<String, Object> value = cropValue(state);
            titleLine(dyn, "home", text(state.get("name")),
                    text(state.get("area")) + " فدان  ·  رطوبة "
                            + text(state.get("moisture")) + "%");
            dyn.addView(label(dyn.getContext(),
                    "الحالة: " + text(value.get("حالة"))
                            + " · ماء ري تقريبي "
                            + text(value.get("ماء_ري_لتر")) + " لتر",
                    13.5f, SahlUI.ACCENT, true), SahlUI.lp(dyn, 6));
            progressInto(dyn, num(state.get("moisture")) / 100);
            actionsInto(dyn,
                    new String[]{"رطوبة أقل", "اسقي دلوقتي"},
                    new boolean[]{false, true},
                    new PressAction[]{
                        () -> setCropMoisture(box,
                                num(state.get("moisture")) - 10),
                        () -> setCropMoisture(box,
                                num(state.get("moisture")) + 20)});
        });
    }
    public static Object glassFarmCropValue(Object view) {
        return cropValue(handle(view, "بطاقة_محصول_مزرعة",
                                "قيمة_محصول_مزرعة"));
    }
    public static Object setCropMoisture(Object view, Object value) {
        Map<String, Object> m = handle(view, "بطاقة_محصول_مزرعة",
                                       "عين_رطوبة_محصول");
        Object moisture = clamp(value, 0, 100);
        if (!moisture.equals(m.get("moisture"))) {
            m.put("moisture", moisture);
            redraw(m);
            fire(m, cropValue(m));
        }
        return cropValue(m);
    }
    public static Object glassFarmCropStatus(Object view) {
        return cropValue(handle(view, "بطاقة_محصول_مزرعة",
                "حالة_محصول_مزرعة")).get("حالة");
    }

    private static Map<String, Object> workshopValue(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("تكلفة", m.get("cost"));
        out.put("تقدم", m.get("progress"));
        out.put("صورة", m.get("image"));
        out.put("حالة", num(m.get("progress")) >= 100
                ? "خلص" : "جاري");
        return out;
    }
    public static Object glassWorkshopCard(ViewGroup parent,
                                           Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 3, 4, "بطاقة_إصلاح_ورشة");
        double cost = num(a[1]);
        if (cost < 0)
            throw new RuntimeException(
                    "تكلفة الإصلاح ماينفعش تكون سالبة");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("__uis", "بطاقة_إصلاح_ورشة");
        m.put("name", text(a[0]));
        m.put("cost", norm(cost));
        m.put("progress", clamp(a[2], 0, 100));
        m.put("image", a.length > 3 ? text(a[3]) : "");
        m.put("__cb", cb[0]);
        return glassCard(parent, m, (dyn, state, box) -> {
            imageInto(dyn, state);
            Map<String, Object> value = workshopValue(state);
            titleLine(dyn, "settings", text(state.get("name")),
                    "تكلفة " + text(state.get("cost")) + " ج.م  ·  "
                            + text(value.get("حالة")));
            dyn.addView(label(dyn.getContext(),
                    "تقدم الإصلاح " + text(state.get("progress")) + "%",
                    13.5f, SahlUI.TEXT, false), SahlUI.lp(dyn, 6));
            progressInto(dyn, num(state.get("progress")) / 100);
            actionsInto(dyn,
                    new String[]{num(state.get("progress")) >= 100
                            ? "الإصلاح خلص" : "قدم الإصلاح"},
                    new boolean[]{true},
                    new PressAction[]{
                        () -> advanceWorkshopRepair(box)});
        });
    }
    public static Object glassWorkshopValue(Object view) {
        return workshopValue(handle(view, "بطاقة_إصلاح_ورشة",
                                    "قيمة_إصلاح_ورشة"));
    }
    public static Object advanceWorkshopRepair(Object view) {
        Map<String, Object> m = handle(view, "بطاقة_إصلاح_ورشة",
                                       "قدم_إصلاح_ورشة");
        if (num(m.get("progress")) < 100) {
            m.put("progress", clamp(
                    num(m.get("progress")) + 10, 0, 100));
            redraw(m);
            fire(m, workshopValue(m));
        }
        return workshopValue(m);
    }
    public static Object setWorkshopCost(Object view, Object value) {
        Map<String, Object> m = handle(view, "بطاقة_إصلاح_ورشة",
                                       "عين_تكلفة_إصلاح");
        double cost = num(value);
        if (cost < 0)
            throw new RuntimeException(
                    "تكلفة الإصلاح ماينفعش تكون سالبة");
        if (!norm(cost).equals(m.get("cost"))) {
            m.put("cost", norm(cost));
            redraw(m);
            fire(m, workshopValue(m));
        }
        return workshopValue(m);
    }

    private static Map<String, Object> museumValue(
            Map<String, Object> m) {
        long discount = (long) num(
                museumGroupDiscount(m.get("visitors")));
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("سعر", m.get("price"));
        out.put("زوار", m.get("visitors"));
        out.put("صورة", m.get("image"));
        out.put("خصم", discount);
        out.put("إجمالي", round1(num(m.get("price"))
                * num(m.get("visitors")) * (100 - discount) / 100));
        return out;
    }
    public static Object glassMuseumCard(ViewGroup parent,
                                         Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 2, 4, "بطاقة_تذكرة_متحف");
        double price = num(a[1]);
        if (price < 0)
            throw new RuntimeException(
                    "سعر التذكرة ماينفعش يكون سالباً");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("__uis", "بطاقة_تذكرة_متحف");
        m.put("name", text(a[0]));
        m.put("price", norm(price));
        m.put("visitors", a.length > 2
                ? (long) num(clamp(a[2], 1, 50)) : 1L);
        m.put("image", a.length > 3 ? text(a[3]) : "");
        m.put("__cb", cb[0]);
        return glassCard(parent, m, (dyn, state, box) -> {
            imageInto(dyn, state);
            Map<String, Object> value = museumValue(state);
            titleLine(dyn, "photo_library", text(state.get("name")),
                    text(state.get("price")) + " ج.م للتذكرة  ·  "
                            + text(state.get("visitors")) + " زوار");
            dyn.addView(label(dyn.getContext(),
                    "خصم مجموعة " + text(value.get("خصم"))
                            + "% · الإجمالي "
                            + text(value.get("إجمالي")) + " ج.م",
                    14f, SahlUI.ACCENT, true), SahlUI.lp(dyn, 6));
            actionsInto(dyn,
                    new String[]{"زائر أقل", "زائر أكتر"},
                    new boolean[]{false, true},
                    new PressAction[]{
                        () -> setMuseumVisitors(box,
                                num(state.get("visitors")) - 1),
                        () -> setMuseumVisitors(box,
                                num(state.get("visitors")) + 1)});
        });
    }
    public static Object glassMuseumValue(Object view) {
        return museumValue(handle(view, "بطاقة_تذكرة_متحف",
                                  "قيمة_تذكرة_متحف"));
    }
    public static Object setMuseumVisitors(Object view, Object value) {
        Map<String, Object> m = handle(view, "بطاقة_تذكرة_متحف",
                                       "عين_زوار_متحف");
        long visitors = (long) num(clamp(value, 1, 50));
        if (!Long.valueOf(visitors).equals(m.get("visitors"))) {
            m.put("visitors", visitors);
            redraw(m);
            fire(m, museumValue(m));
        }
        return museumValue(m);
    }
    public static Object glassMuseumTotal(Object view) {
        return museumValue(handle(view, "بطاقة_تذكرة_متحف",
                "إجمالي_تذكرة_متحف")).get("إجمالي");
    }

    private static Map<String, Object> gymValue(
            Map<String, Object> m) {
        long remaining = (long) num(m.get("total"))
                - (long) num(m.get("used"));
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("حصص", m.get("total"));
        out.put("مستخدم", m.get("used"));
        out.put("باقي", remaining);
        out.put("صورة", m.get("image"));
        out.put("نسبة_مستخدم", round1(num(m.get("used"))
                / num(m.get("total")) * 100));
        out.put("تجديد_قريب", gymRenewalNeeded(remaining,
                                                m.get("total")));
        return out;
    }
    public static Object glassGymCard(ViewGroup parent,
                                      Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 2, 4, "بطاقة_اشتراك_نادي");
        long total = (long) num(a[1]);
        if (total <= 0)
            throw new RuntimeException(
                    "حصص الاشتراك لازم تكون موجبة");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("__uis", "بطاقة_اشتراك_نادي");
        m.put("name", text(a[0]));
        m.put("total", total);
        m.put("used", a.length > 2
                ? (long) num(clamp(a[2], 0, total)) : 0L);
        m.put("image", a.length > 3 ? text(a[3]) : "");
        m.put("__cb", cb[0]);
        return glassCard(parent, m, (dyn, state, box) -> {
            imageInto(dyn, state);
            Map<String, Object> value = gymValue(state);
            titleLine(dyn, "bolt", text(state.get("name")),
                    "استخدمت " + text(state.get("used")) + " من "
                            + text(state.get("total")) + " حصة");
            dyn.addView(label(dyn.getContext(),
                    "باقي " + text(value.get("باقي")) + " حصة"
                            + (Boolean.TRUE.equals(
                                    value.get("تجديد_قريب"))
                                    ? " · التجديد قرب" : ""),
                    14f, SahlUI.ACCENT, true), SahlUI.lp(dyn, 6));
            progressInto(dyn, num(state.get("used"))
                    / num(state.get("total")));
            actionsInto(dyn,
                    new String[]{num(value.get("باقي")) <= 0
                            ? "الحصص خلصت" : "استخدم حصة"},
                    new boolean[]{true},
                    new PressAction[]{() -> useGymSession(box)});
        });
    }
    public static Object glassGymValue(Object view) {
        return gymValue(handle(view, "بطاقة_اشتراك_نادي",
                               "قيمة_اشتراك_نادي"));
    }
    public static Object useGymSession(Object view) {
        Map<String, Object> m = handle(view, "بطاقة_اشتراك_نادي",
                                       "استخدم_حصة_نادي");
        long used = (long) num(m.get("used"));
        if (used < (long) num(m.get("total"))) {
            m.put("used", used + 1);
            redraw(m);
            fire(m, gymValue(m));
        }
        return gymValue(m);
    }
    public static Object glassGymRemaining(Object view) {
        return gymValue(handle(view, "بطاقة_اشتراك_نادي",
                "حصص_باقية_نادي")).get("باقي");
    }
}
