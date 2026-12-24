package com.sahl.runtime;

import android.app.Activity;
import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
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
import android.widget.SeekBar;
import android.widget.TextView;

import java.io.InputStream;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * موجة 43 — أندرويد وتصميم: رسوم توزيع تكراري وصندوق إحصائي
 * وشلال ووافل (Canvas)، منتقيات يوم أسبوع ونطاق وقت وعملة
 * وأيقونة، حقلا نسبة ولون ست عشري، وزجاج أدوات وإشعارات
 * ومنتج وفئات وحدث ومحادثات. نفس دلالات wave43_android.py.
 * حدود: الإشعارات والمنتج والحدث والمحادثات حالة وردود من
 * بيانات معطاة، مش خدمة إشعارات ولا متجر ولا حجز ولا
 * مراسلة؛ الزجاج تدرج شفاف بلمعة وحدود، والضبابية
 * الحقيقية في زجاج_سائل (موجة 13) على API 31+.
 */
public final class SahlWave43 {
    private SahlWave43() {}

    private static final int[] PALETTE = {
        0xFF256B57, 0xFF4E8A74, 0xFF8A6D3B,
        0xFF2C6E7F, 0xFF7FB894, 0xFFB08968,
        0xFF5B7A6F, 0xFF9C7B54};
    private static final String[] WEEKDAYS = {
        "السبت", "الأحد", "الاثنين", "الثلاثاء",
        "الأربعاء", "الخميس", "الجمعة"};
    private static final String[][] CURRENCIES = {
        {"EGP", "جنيه مصري", "ج.م"}, {"USD", "دولار", "$"},
        {"EUR", "يورو", "€"}, {"SAR", "ريال سعودي", "ر.س"},
        {"AED", "درهم إماراتي", "د.إ"},
        {"GBP", "جنيه إسترليني", "£"}, {"KWD", "دينار كويتي", "د.ك"}};
    private static final String[] DEFAULT_ICONS = {
        "home", "star", "favorite", "schedule", "apps", "settings",
        "search", "notifications", "map", "photo_library",
        "check_circle", "bolt"};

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
            if (kind.equals(m.get("__ui43"))) return m;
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
    private static List<String> titlesOf(
            List<Map<String, Object>> items, String key) {
        List<String> out = new ArrayList<>();
        for (Map<String, Object> m : items) out.add(text(m.get(key)));
        return out;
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
        for (Map<String, Object> m : items)
            out.add(new LinkedHashMap<>(m));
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

    // ---------------- دوال نقية (مفسر = Java بالحرف) ----------------
    public static Object histogramBins(Object values, Object... rest) {
        List<Object> raw = listOf(values);
        List<Object> out = new ArrayList<>();
        if (raw == null || raw.isEmpty()) return out;
        int count = rest.length > 0
                ? Math.max(1, Math.min(20,
                        (int) num(rest[0]) == 0 ? 6 : (int) num(rest[0])))
                : 6;
        double lo = Double.POSITIVE_INFINITY;
        double hi = Double.NEGATIVE_INFINITY;
        for (Object v : raw) {
            lo = Math.min(lo, num(v));
            hi = Math.max(hi, num(v));
        }
        if (lo == hi) {
            Map<String, Object> one = new LinkedHashMap<>();
            one.put("بداية", norm(lo));
            one.put("نهاية", norm(hi));
            one.put("عدد", (long) raw.size());
            out.add(one);
            return out;
        }
        double width = (hi - lo) / count;
        for (int i = 0; i < count; i++) {
            double start = lo + width * i;
            double end = lo + width * (i + 1);
            long n = 0;
            for (Object v : raw) {
                double x = num(v);
                if ((x >= start && x < end)
                        || (i == count - 1 && x == hi)) n++;
            }
            Map<String, Object> bin = new LinkedHashMap<>();
            bin.put("بداية", round1(start));
            bin.put("نهاية", round1(end));
            bin.put("عدد", n);
            out.add(bin);
        }
        return out;
    }
    private static double percentile(List<Double> sorted, double p) {
        if (sorted.size() == 1) return sorted.get(0);
        double pos = p * (sorted.size() - 1);
        int base = (int) Math.floor(pos);
        double frac = pos - base;
        int next = Math.min(base + 1, sorted.size() - 1);
        return sorted.get(base)
                + frac * (sorted.get(next) - sorted.get(base));
    }
    public static Object boxSummary(Object values) {
        List<Object> raw = listOf(values);
        Map<String, Object> out = new LinkedHashMap<>();
        if (raw == null || raw.isEmpty()) {
            out.put("أدنى", 0L); out.put("ربع_أول", 0L);
            out.put("وسيط", 0L); out.put("ربع_ثالث", 0L);
            out.put("أعلى", 0L); out.put("عدد", 0L);
            return out;
        }
        List<Double> sorted = new ArrayList<>();
        for (Object v : raw) sorted.add(num(v));
        Collections.sort(sorted);
        out.put("أدنى", norm(sorted.get(0)));
        out.put("ربع_أول", round1(percentile(sorted, 0.25)));
        out.put("وسيط", round1(percentile(sorted, 0.5)));
        out.put("ربع_ثالث", round1(percentile(sorted, 0.75)));
        out.put("أعلى", norm(sorted.get(sorted.size() - 1)));
        out.put("عدد", (long) sorted.size());
        return out;
    }
    public static Object waffleCells(Object values) {
        List<Object> raw = listOf(values);
        List<Object> out = new ArrayList<>();
        if (raw == null) return out;
        double total = 0;
        for (Object v : raw) total += Math.max(0, num(v));
        if (total <= 0) {
            for (int i = 0; i < raw.size(); i++) out.add(0L);
            return out;
        }
        double[] exact = new double[raw.size()];
        long[] cells = new long[raw.size()];
        long sum = 0;
        for (int i = 0; i < raw.size(); i++) {
            exact[i] = Math.max(0, num(raw.get(i))) / total * 100;
            cells[i] = (long) Math.floor(exact[i]);
            sum += cells[i];
        }
        List<Integer> order = new ArrayList<>();
        for (int i = 0; i < raw.size(); i++) order.add(i);
        order.sort((a, b) -> {
            int cmp = Double.compare(exact[b] - cells[b],
                                     exact[a] - cells[a]);
            return cmp != 0 ? cmp : Integer.compare(a, b);
        });
        for (int i = 0; i < 100 - sum; i++) cells[order.get(i)]++;
        for (long cell : cells) out.add(cell);
        return out;
    }
    public static Object normalizeHex(Object value) {
        String t = text(value).trim();
        if (!t.matches("#?[0-9A-Fa-f]{3}([0-9A-Fa-f]{3})?"))
            return "";
        String digits = t.replace("#", "").toUpperCase();
        if (digits.length() == 3) {
            StringBuilder sb = new StringBuilder();
            for (char ch : digits.toCharArray()) {
                sb.append(ch).append(ch);
            }
            digits = sb.toString();
        }
        return "#" + digits;
    }
    public static Object isValidHex(Object value) {
        return !text(normalizeHex(value)).isEmpty();
    }
    public static Object timeMinutes(Object value) {
        String t = text(value).trim();
        if (!t.matches("\\d{1,2}:\\d{2}")) return -1L;
        String[] parts = t.split(":");
        int hours = Integer.parseInt(parts[0]);
        int minutes = Integer.parseInt(parts[1]);
        if (hours > 23 || minutes > 59) return -1L;
        return (long) (hours * 60 + minutes);
    }
    public static Object minutesTime(Object value) {
        int total = ((int) num(value)) % 1440;
        if (total < 0) total += 1440;
        return String.format("%02d:%02d", total / 60, total % 60);
    }
    public static Object currencySymbol(Object code) {
        String wanted = text(code).trim().toUpperCase();
        for (String[] cur : CURRENCIES)
            if (cur[0].equals(wanted)) return cur[2];
        return "";
    }
    public static Object android43Components() {
        return new ArrayList<>(Arrays.asList(
                "رسم_توزيع_تكراري", "رسم_صندوق_إحصائي", "رسم_شلال",
                "رسم_وافل", "منتقي_يوم_أسبوع", "منتقي_نطاق_وقت",
                "منتقي_عملة", "حقل_نسبة", "حقل_لون_ست_عشري",
                "منتقي_أيقونة", "شريط_أدوات_زجاجي",
                "قائمة_إشعارات_زجاجية", "بطاقة_منتج_زجاجية",
                "شبكة_فئات_زجاجية", "بطاقة_حدث_زجاجية",
                "قائمة_محادثات_زجاجية"));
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
    private static List<Object> validateValues(Object v, int lo, int hi,
                                               String label) {
        List<Object> out = new ArrayList<>();
        for (Object x : items(v, lo, hi, label)) out.add(norm(num(x)));
        return out;
    }
    private static List<Map<String, Object>> titled(
            Object value, int lo, int hi, String label,
            boolean signed) {
        List<Map<String, Object>> out = new ArrayList<>();
        List<String> titles = new ArrayList<>();
        for (Object item : items(value, lo, hi, label)) {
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
            } else throw new RuntimeException(
                    "عنصر " + label + " لازم {عنوان، قيمة}");
            if (title.isEmpty() || titles.contains(title))
                throw new RuntimeException("عنصر " + label
                        + " من غير عنوان أو عنوانه مكرر");
            if (!signed && amount < 0) throw new RuntimeException(
                    "قيم " + label + " ماينفعش تكون سالبة");
            titles.add(title);
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("عنوان", title);
            o.put("قيمة", norm(amount));
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateWaterfall(
            Object v) {
        List<Map<String, Object>> out = new ArrayList<>();
        double total = 0;
        for (Map<String, Object> item
                : titled(v, 2, 10, "رسم_شلال", true)) {
            total += num(item.get("قيمة"));
            Map<String, Object> o = new LinkedHashMap<>(item);
            o.put("تراكمي", norm(total));
            out.add(o);
        }
        return out;
    }
    @SuppressWarnings("unchecked")
    private static List<Map<String, Object>> validateWaffle(Object v) {
        List<Map<String, Object>> items =
                titled(v, 2, 6, "رسم_وافل", false);
        List<Object> vals = new ArrayList<>();
        double total = 0;
        for (Map<String, Object> i : items) {
            vals.add(i.get("قيمة"));
            total += num(i.get("قيمة"));
        }
        if (total <= 0) throw new RuntimeException(
                "رسم_وافل مجموع قيمه لازم يكون موجباً");
        List<Object> cells = (List<Object>) waffleCells(vals);
        List<Map<String, Object>> out = new ArrayList<>();
        for (int i = 0; i < items.size(); i++) {
            Map<String, Object> o = new LinkedHashMap<>(items.get(i));
            o.put("خلايا", cells.get(i));
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateActions(
            Object value, int lo, int hi, String label) {
        List<Map<String, Object>> out = new ArrayList<>();
        List<String> titles = new ArrayList<>();
        for (Object item : items(value, lo, hi, label)) {
            Map<String, Object> m = mapOf(item);
            String title = m != null
                    ? text(getAny(m, "عنوان", "title")) : text(item);
            String icon = m != null
                    ? text(getAny(m, "أيقونة", "icon")) : "apps";
            if (title.isEmpty() || titles.contains(title))
                throw new RuntimeException("إجراء " + label
                        + " من غير عنوان أو عنوانه مكرر");
            titles.add(title);
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("عنوان", title);
            o.put("أيقونة", icon.isEmpty() ? "apps" : icon);
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateNotifications(
            Object v) {
        List<Map<String, Object>> out = new ArrayList<>();
        List<String> titles = new ArrayList<>();
        for (Object item : items(v, 1, 30, "قائمة_إشعارات_زجاجية")) {
            Map<String, Object> m = mapOf(item);
            String title = m != null
                    ? text(getAny(m, "عنوان", "title")) : text(item);
            if (title.isEmpty() || titles.contains(title))
                throw new RuntimeException(
                        "إشعار زجاجي من غير عنوان أو عنوانه مكرر");
            titles.add(title);
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("عنوان", title);
            o.put("نص", m != null ? text(getAny(m, "نص", "note")) : "");
            o.put("وقت", m != null ? text(getAny(m, "وقت", "time")) : "");
            String icon = m != null
                    ? text(getAny(m, "أيقونة", "icon")) : "";
            o.put("أيقونة", icon.isEmpty() ? "notifications" : icon);
            Object read = m != null ? getAny(m, "مقروء", "read") : null;
            o.put("مقروء", Boolean.TRUE.equals(read)
                    || (read instanceof Number && num(read) != 0));
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateCategories(
            Object v) {
        List<Map<String, Object>> out = new ArrayList<>();
        List<String> titles = new ArrayList<>();
        for (Object item : items(v, 2, 12, "شبكة_فئات_زجاجية")) {
            Map<String, Object> m = mapOf(item);
            String title = m != null
                    ? text(getAny(m, "عنوان", "title")) : text(item);
            if (title.isEmpty() || titles.contains(title))
                throw new RuntimeException(
                        "فئة زجاجية من غير عنوان أو عنوانها مكرر");
            double count = m != null
                    ? num(getAny(m, "عدد", "count")) : 0;
            if (count < 0) throw new RuntimeException(
                    "عدد الفئة ماينفعش يكون سالباً");
            titles.add(title);
            String icon = m != null
                    ? text(getAny(m, "أيقونة", "icon")) : "";
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("عنوان", title);
            o.put("أيقونة", icon.isEmpty() ? "apps" : icon);
            o.put("عدد", norm(count));
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateChats(Object v) {
        List<Map<String, Object>> out = new ArrayList<>();
        List<String> names = new ArrayList<>();
        for (Object item : items(v, 1, 30, "قائمة_محادثات_زجاجية")) {
            Map<String, Object> m = mapOf(item);
            String name = text(item);
            if (m != null) {
                Object raw = getAny(m, "اسم", "name");
                if (raw == null) raw = m.get("عنوان");
                name = text(raw);
            }
            if (name.isEmpty() || names.contains(name))
                throw new RuntimeException(
                        "محادثة زجاجية من غير اسم أو اسمها مكرر");
            long unread = m != null
                    ? (long) num(getAny(m, "غير_مقروء", "unread")) : 0;
            if (unread < 0) throw new RuntimeException(
                    "غير المقروء ماينفعش يكون سالباً");
            names.add(name);
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("اسم", name);
            o.put("رسالة", m != null
                    ? text(getAny(m, "رسالة", "message")) : "");
            o.put("وقت", m != null ? text(getAny(m, "وقت", "time")) : "");
            o.put("غير_مقروء", unread);
            o.put("صورة", m != null
                    ? text(getAny(m, "صورة", "image")) : "");
            out.add(o);
        }
        return out;
    }

    // ---------------- رسوم Canvas ----------------
    private static final class Chart43View extends View {
        private final Map<String, Object> m;
        private final String kind;
        Chart43View(Context c, Map<String, Object> state, String kind) {
            super(c);
            this.m = state;
            this.kind = kind;
            setContentDescription(kind);
        }
        @Override protected void onMeasure(int w, int h) {
            int width = MeasureSpec.getSize(w);
            if (width <= 0) width = dp(getContext(), 320);
            int height = "وافل".equals(kind) ? 240 : 210;
            setMeasuredDimension(width, dp(getContext(), height));
        }
        @SuppressWarnings("unchecked")
        @Override protected void onDraw(Canvas canvas) {
            super.onDraw(canvas);
            Context c = getContext();
            Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
            float pad = dp(c, 10), w = getWidth() - pad * 2;
            float top = dp(c, 12), bottom = getHeight() - dp(c, 26);
            float height = Math.max(1, bottom - top);
            if ("توزيع".equals(kind)) {
                List<Map<String, Object>> bins =
                        (List<Map<String, Object>>) m.get("value");
                double max = 0;
                for (Map<String, Object> b : bins)
                    max = Math.max(max, num(b.get("عدد")));
                if (max == 0) max = 1;
                float slot = w / bins.size();
                for (int i = 0; i < bins.size(); i++) {
                    float bh = (float) (height
                            * num(bins.get(i).get("عدد")) / max);
                    p.setStyle(Paint.Style.FILL);
                    p.setColor(PALETTE[i % PALETTE.length]);
                    canvas.drawRoundRect(new RectF(
                            pad + i * slot + dp(c, 3), bottom - bh,
                            pad + (i + 1) * slot - dp(c, 3), bottom),
                            dp(c, 7), dp(c, 7), p);
                    p.setColor(SahlUI.TEXT);
                    p.setTextSize(dp(c, 12));
                    p.setTextAlign(Paint.Align.CENTER);
                    canvas.drawText(text(bins.get(i).get("عدد")),
                            pad + i * slot + slot / 2,
                            bottom - bh - dp(c, 5), p);
                    p.setColor(SahlUI.TEXT_DIM);
                    p.setTextSize(dp(c, 10.5f));
                    canvas.drawText(text(bins.get(i).get("بداية")),
                            pad + i * slot + slot / 2,
                            bottom + dp(c, 16), p);
                }
            } else if ("صندوق".equals(kind)) {
                Map<String, Object> s =
                        (Map<String, Object>) m.get("value");
                final double lo = num(s.get("أدنى"));
                final double hi = num(s.get("أعلى")) == lo
                        ? lo + 1 : num(s.get("أعلى"));
                float y = top + height / 2;
                java.util.function.DoubleFunction<Float> x = v ->
                        (float) (pad + (v - lo) / (hi - lo) * w);
                p.setStyle(Paint.Style.STROKE);
                p.setStrokeWidth(dp(c, 2.5f));
                p.setColor(SahlUI.TEXT_DIM);
                canvas.drawLine(x.apply(lo), y, x.apply(hi), y, p);
                canvas.drawLine(x.apply(lo), y - dp(c, 26),
                        x.apply(lo), y + dp(c, 26), p);
                canvas.drawLine(x.apply(hi), y - dp(c, 26),
                        x.apply(hi), y + dp(c, 26), p);
                p.setStyle(Paint.Style.FILL);
                p.setColor(0xFFDCEBE2);
                canvas.drawRoundRect(new RectF(
                        x.apply(num(s.get("ربع_أول"))), y - dp(c, 42),
                        x.apply(num(s.get("ربع_ثالث"))), y + dp(c, 42)),
                        dp(c, 12), dp(c, 12), p);
                p.setStyle(Paint.Style.STROKE);
                p.setColor(PALETTE[0]);
                canvas.drawRoundRect(new RectF(
                        x.apply(num(s.get("ربع_أول"))), y - dp(c, 42),
                        x.apply(num(s.get("ربع_ثالث"))), y + dp(c, 42)),
                        dp(c, 12), dp(c, 12), p);
                p.setStrokeWidth(dp(c, 4));
                canvas.drawLine(x.apply(num(s.get("وسيط"))),
                        y - dp(c, 42), x.apply(num(s.get("وسيط"))),
                        y + dp(c, 42), p);
                p.setStyle(Paint.Style.FILL);
                p.setColor(SahlUI.TEXT);
                p.setTextSize(dp(c, 12));
                p.setTextAlign(Paint.Align.CENTER);
                canvas.drawText("الوسيط " + text(s.get("وسيط")),
                        x.apply(num(s.get("وسيط"))),
                        y - dp(c, 54), p);
                p.setColor(SahlUI.TEXT_DIM);
                canvas.drawText(text(s.get("أدنى")), x.apply(lo),
                        y + dp(c, 48), p);
                canvas.drawText(text(s.get("أعلى")), x.apply(hi),
                        y + dp(c, 48), p);
            } else if ("شلال".equals(kind)) {
                List<Map<String, Object>> rows =
                        (List<Map<String, Object>>) m.get("value");
                double min = 0, max = 0, run = 0;
                for (Map<String, Object> r : rows) {
                    run += num(r.get("قيمة"));
                    min = Math.min(min, run);
                    max = Math.max(max, run);
                }
                final double yMin = min;
                final double yMax = max == min ? min + 1 : max;
                java.util.function.DoubleFunction<Float> y = v ->
                        (float) (bottom - (v - yMin) / (yMax - yMin)
                                * height);
                float slot = w / rows.size();
                double before = 0;
                for (int i = 0; i < rows.size(); i++) {
                    double delta = num(rows.get(i).get("قيمة"));
                    double after = before + delta;
                    float x0 = pad + i * slot + dp(c, 5);
                    float x1 = pad + (i + 1) * slot - dp(c, 5);
                    p.setStyle(Paint.Style.FILL);
                    p.setColor(delta >= 0 ? PALETTE[0] : 0xFFB08968);
                    canvas.drawRoundRect(new RectF(x0,
                            Math.min(y.apply(before), y.apply(after)),
                            x1,
                            Math.max(y.apply(before), y.apply(after))
                                    + dp(c, 3)),
                            dp(c, 7), dp(c, 7), p);
                    if (i + 1 < rows.size()) {
                        p.setStyle(Paint.Style.STROKE);
                        p.setStrokeWidth(dp(c, 1.5f));
                        p.setColor(SahlUI.TEXT_DIM);
                        canvas.drawLine(x1, y.apply(after),
                                pad + (i + 1) * slot + dp(c, 5),
                                y.apply(after), p);
                    }
                    p.setStyle(Paint.Style.FILL);
                    p.setColor(SahlUI.TEXT);
                    p.setTextSize(dp(c, 11));
                    p.setTextAlign(Paint.Align.CENTER);
                    canvas.drawText((delta >= 0 ? "+" : "")
                                    + text(rows.get(i).get("قيمة")),
                            (x0 + x1) / 2,
                            Math.min(y.apply(before), y.apply(after))
                                    - dp(c, 5), p);
                    p.setColor(SahlUI.TEXT_DIM);
                    p.setTextSize(dp(c, 10.5f));
                    canvas.drawText(text(rows.get(i).get("عنوان")),
                            (x0 + x1) / 2, bottom + dp(c, 16), p);
                    before = after;
                }
            } else { // وافل 10x10
                List<Map<String, Object>> rows =
                        (List<Map<String, Object>>) m.get("value");
                float grid = Math.min(height, w * 0.52f);
                float cell = grid / 10f;
                int index = 0;
                for (int i = 0; i < rows.size(); i++) {
                    int cells = (int) num(rows.get(i).get("خلايا"));
                    p.setStyle(Paint.Style.FILL);
                    p.setColor(PALETTE[i % PALETTE.length]);
                    for (int k = 0; k < cells; k++, index++) {
                        int col = index % 10;
                        int rowIdx = index / 10;
                        float x0 = pad + col * cell + dp(c, 1.5f);
                        float y0 = top + rowIdx * cell + dp(c, 1.5f);
                        canvas.drawRoundRect(new RectF(x0, y0,
                                x0 + cell - dp(c, 3),
                                y0 + cell - dp(c, 3)),
                                dp(c, 4), dp(c, 4), p);
                    }
                }
                float lx = pad + grid + dp(c, 22);
                float rowH = height / rows.size();
                for (int i = 0; i < rows.size(); i++) {
                    float y = top + i * rowH + rowH / 2;
                    p.setStyle(Paint.Style.FILL);
                    p.setColor(PALETTE[i % PALETTE.length]);
                    canvas.drawCircle(lx, y, dp(c, 6), p);
                    p.setColor(SahlUI.TEXT);
                    p.setTextSize(dp(c, 13));
                    p.setTextAlign(Paint.Align.LEFT);
                    canvas.drawText(text(rows.get(i).get("عنوان"))
                                    + "  "
                                    + text(rows.get(i).get("خلايا"))
                                    + "%",
                            lx + dp(c, 14), y + dp(c, 5), p);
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
        Chart43View view = new Chart43View(parent.getContext(), m,
                                           drawKind);
        view.setContentDescription(title);
        box.addView(view, SahlUI.lp(box, 8));
        m.put("__redraw", (Runnable) view::invalidate);
        return box;
    }
    @SuppressWarnings("unchecked")
    public static Object histogramChart(ViewGroup parent,
                                        Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "رسم_توزيع_تكراري");
        List<Object> values = validateValues(a[0], 2, 500,
                                             "رسم_توزيع_تكراري");
        long bins = a.length > 1
                ? (long) num(clamp(a[1], 2, 20)) : 6;
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("__ui43", "رسم_توزيع_تكراري");
        m.put("values", values);
        m.put("bins", bins);
        m.put("value", histogramBins(values, bins));
        m.put("__cb", cb[0]);
        return chartShell(parent, m, "توزيع", "رسم توزيع تكراري");
    }
    @SuppressWarnings("unchecked")
    public static Object histogramValue(Object view) {
        Map<String, Object> m = handle(view, "رسم_توزيع_تكراري",
                                       "قيمة_توزيع");
        return copyMaps((List<Map<String, Object>>) m.get("value"));
    }
    public static Object updateHistogram(Object view, Object values,
                                         Object... rest) {
        Map<String, Object> m = handle(view, "رسم_توزيع_تكراري",
                                       "حدث_توزيع");
        m.put("values", validateValues(values, 2, 500,
                                       "رسم_توزيع_تكراري"));
        if (rest.length > 0) m.put("bins", (long) num(clamp(rest[0], 2, 20)));
        m.put("value", histogramBins(m.get("values"), m.get("bins")));
        redraw(m);
        Object out = histogramValue(view);
        fire(m, out);
        return out;
    }
    @SuppressWarnings("unchecked")
    public static Object histogramPeak(Object view) {
        Map<String, Object> m = handle(view, "رسم_توزيع_تكراري",
                                       "أكثر_فئة_تكرار");
        Map<String, Object> best = null;
        for (Map<String, Object> bin
                : (List<Map<String, Object>>) m.get("value"))
            if (best == null
                    || num(bin.get("عدد")) > num(best.get("عدد")))
                best = bin;
        return new LinkedHashMap<>(best);
    }
    public static Object boxPlot(ViewGroup parent, Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "رسم_صندوق_إحصائي");
        List<Object> values = validateValues(a[0], 4, 500,
                                             "رسم_صندوق_إحصائي");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("__ui43", "رسم_صندوق_إحصائي");
        m.put("values", values);
        m.put("value", boxSummary(values));
        m.put("__cb", cb[0]);
        return chartShell(parent, m, "صندوق", "رسم صندوق إحصائي");
    }
    @SuppressWarnings("unchecked")
    public static Object boxPlotValue(Object view) {
        Map<String, Object> m = handle(view, "رسم_صندوق_إحصائي",
                                       "قيمة_صندوق");
        return new LinkedHashMap<>(
                (Map<String, Object>) m.get("value"));
    }
    public static Object updateBoxPlot(Object view, Object values) {
        Map<String, Object> m = handle(view, "رسم_صندوق_إحصائي",
                                       "حدث_صندوق");
        m.put("values", validateValues(values, 4, 500,
                                       "رسم_صندوق_إحصائي"));
        m.put("value", boxSummary(m.get("values")));
        redraw(m);
        Object out = boxPlotValue(view);
        fire(m, out);
        return out;
    }
    @SuppressWarnings("unchecked")
    public static Object boxIqr(Object view) {
        Map<String, Object> s = (Map<String, Object>) handle(
                view, "رسم_صندوق_إحصائي", "مدى_ربيعي").get("value");
        return round1(num(s.get("ربع_ثالث")) - num(s.get("ربع_أول")));
    }
    private interface Validator43 { Object validate(Object v); }
    private static Object titledChart(ViewGroup parent, Object[] args,
                                      String kind, String drawKind,
                                      String title,
                                      Validator43 validator) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, kind);
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("__ui43", kind);
        m.put("value", validator.validate(a[0]));
        m.put("__cb", cb[0]);
        return chartShell(parent, m, drawKind, title);
    }
    public static Object waterfallChart(ViewGroup parent,
                                        Object... args) {
        return titledChart(parent, args, "رسم_شلال", "شلال",
                "رسم شلال", SahlWave43::validateWaterfall);
    }
    public static Object waffleChart(ViewGroup parent, Object... args) {
        return titledChart(parent, args, "رسم_وافل", "وافل",
                "رسم وافل", SahlWave43::validateWaffle);
    }
    @SuppressWarnings("unchecked")
    private static Object titledValue(Object view, String kind,
                                      String name) {
        return copyMaps((List<Map<String, Object>>) handle(
                view, kind, name).get("value"));
    }
    private static Object titledUpdate(Object view, Object value,
                                       String kind, String name,
                                       Validator43 validator) {
        Map<String, Object> m = handle(view, kind, name);
        m.put("value", validator.validate(value));
        redraw(m);
        Object out = titledValue(view, kind, name);
        fire(m, out);
        return out;
    }
    public static Object waterfallValue(Object view) {
        return titledValue(view, "رسم_شلال", "قيمة_شلال");
    }
    public static Object updateWaterfall(Object view, Object value) {
        return titledUpdate(view, value, "رسم_شلال", "حدث_شلال",
                            SahlWave43::validateWaterfall);
    }
    @SuppressWarnings("unchecked")
    public static Object waterfallTotal(Object view) {
        List<Map<String, Object>> rows =
                (List<Map<String, Object>>) handle(
                        view, "رسم_شلال", "مجموع_شلال").get("value");
        return rows.get(rows.size() - 1).get("تراكمي");
    }
    public static Object waffleValue(Object view) {
        return titledValue(view, "رسم_وافل", "قيمة_وافل");
    }
    public static Object updateWaffle(Object view, Object value) {
        return titledUpdate(view, value, "رسم_وافل", "حدث_وافل",
                            SahlWave43::validateWaffle);
    }
    @SuppressWarnings("unchecked")
    public static Object waffleItemCells(Object view, Object item) {
        List<Map<String, Object>> rows =
                (List<Map<String, Object>>) handle(
                        view, "رسم_وافل", "خلايا_وافل").get("value");
        return rows.get(indexOf(titlesOf(rows, "عنوان"), item,
                                "عنصر وافل")).get("خلايا");
    }

    // ---------------- منتقيات وحقول ----------------
    private interface ChipAction { void press(String title); }
    private static void chips(LinearLayout box, List<String> titles,
                              java.util.Set<String> selected,
                              int perRow, ChipAction action) {
        Context c = box.getContext();
        LinearLayout current = null;
        for (int i = 0; i < titles.size(); i++) {
            if (i % perRow == 0) {
                current = row(c);
                box.addView(current, SahlUI.lp(box, 6));
            }
            String title = titles.get(i);
            TextView chip = pill(c, title, selected.contains(title));
            LinearLayout.LayoutParams lp = weight();
            lp.setMarginEnd(dp(c, 6));
            chip.setOnClickListener(v -> action.press(title));
            current.addView(chip, lp);
        }
    }
    @SuppressWarnings("unchecked")
    private static List<Object> weekdayOut(Map<String, Object> m) {
        return new ArrayList<>((List<Object>) m.get("value"));
    }
    private static void weekdaySet(Map<String, Object> m,
                                   List<Object> selected) {
        List<Object> ordered = new ArrayList<>();
        for (String day : WEEKDAYS)
            if (selected.contains(day)) ordered.add(day);
        if (!ordered.equals(m.get("value"))) {
            m.put("value", ordered);
            redraw(m);
            fire(m, weekdayOut(m));
        }
    }
    public static Object weekdayPicker(ViewGroup parent,
                                       Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "منتقي_يوم_أسبوع");
        List<Object> selected = new ArrayList<>();
        if (a.length > 1 && a[1] != null) {
            List<Object> raw = listOf(a[1]);
            if (raw == null) throw new RuntimeException(
                    "منتقي_يوم_أسبوع المختار قائمة أيام");
            for (Object item : raw) {
                String day = text(item);
                if (!Arrays.asList(WEEKDAYS).contains(day))
                    throw new RuntimeException(
                            "يوم مش معروف «" + day + "»");
                if (!selected.contains(day)) selected.add(day);
            }
        }
        LinearLayout box = card(parent, false);
        Map<String, Object> m = state(box);
        m.put("__ui43", "منتقي_يوم_أسبوع");
        m.put("title", text(a[0]));
        m.put("value", new ArrayList<>());
        m.put("__cb", cb[0]);
        head(box, "schedule", text(a[0]));
        LinearLayout dynamic = new LinearLayout(parent.getContext());
        dynamic.setOrientation(LinearLayout.VERTICAL);
        box.addView(dynamic, SahlUI.lp(box, 4));
        m.put("__redraw", (Runnable) () -> {
            dynamic.removeAllViews();
            java.util.Set<String> chosen = new java.util.HashSet<>();
            for (Object day : weekdayOut(m)) chosen.add(text(day));
            chips(dynamic, Arrays.asList(WEEKDAYS), chosen, 4, day -> {
                List<Object> next = weekdayOut(m);
                if (next.contains(day)) next.remove(day);
                else next.add(day);
                weekdaySet(m, next);
            });
        });
        List<Object> ordered = new ArrayList<>();
        for (String day : WEEKDAYS)
            if (selected.contains(day)) ordered.add(day);
        m.put("value", ordered);
        redraw(m);
        return box;
    }
    public static Object weekdayValue(Object view) {
        return weekdayOut(handle(view, "منتقي_يوم_أسبوع",
                                 "قيمة_يوم_أسبوع"));
    }
    public static Object toggleWeekday(Object view, Object value) {
        Map<String, Object> m = handle(view, "منتقي_يوم_أسبوع",
                                       "بدل_يوم_أسبوع");
        String day = WEEKDAYS[indexOf(Arrays.asList(WEEKDAYS), value,
                                      "يوم")];
        List<Object> next = weekdayOut(m);
        if (next.contains(day)) next.remove(day);
        else next.add(day);
        weekdaySet(m, next);
        return weekdayOut(m);
    }
    public static Object setWeekdays(Object view, Object value) {
        Map<String, Object> m = handle(view, "منتقي_يوم_أسبوع",
                                       "عين_أيام_أسبوع");
        List<Object> raw = listOf(value);
        if (raw == null) throw new RuntimeException(
                "عين_أيام_أسبوع بياخد قائمة");
        List<Object> selected = new ArrayList<>();
        for (Object item : raw) {
            String day = text(item);
            if (!Arrays.asList(WEEKDAYS).contains(day))
                throw new RuntimeException("يوم مش معروف «" + day + "»");
            if (!selected.contains(day)) selected.add(day);
        }
        weekdaySet(m, selected);
        return weekdayOut(m);
    }
    public static Object weekdayCount(Object view) {
        return (long) weekdayOut(handle(view, "منتقي_يوم_أسبوع",
                                        "عدد_أيام_مختارة")).size();
    }
    private static Map<String, Object> rangeValue(long start, long end) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("بداية", minutesTime(start));
        out.put("نهاية", minutesTime(end));
        out.put("دقائق", end - start);
        return out;
    }
    private static long[] parseRange(Object startRaw, Object endRaw) {
        long start = (long) num(timeMinutes(startRaw));
        long end = (long) num(timeMinutes(endRaw));
        if (start < 0 || end < 0) throw new RuntimeException(
                "منتقي_نطاق_وقت وقت بصيغة HH:MM");
        if (end <= start) throw new RuntimeException(
                "منتقي_نطاق_وقت النهاية لازم بعد البداية");
        return new long[]{start, end};
    }
    public static Object timeRangePicker(ViewGroup parent,
                                         Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 3, "منتقي_نطاق_وقت");
        long[] range = parseRange(a.length > 1 ? a[1] : "09:00",
                                  a.length > 2 ? a[2] : "17:00");
        LinearLayout box = card(parent, false);
        Map<String, Object> m = state(box);
        m.put("__ui43", "منتقي_نطاق_وقت");
        m.put("title", text(a[0]));
        m.put("start", range[0]);
        m.put("end", range[1]);
        m.put("value", rangeValue(range[0], range[1]));
        m.put("__cb", cb[0]);
        head(box, "schedule", text(a[0]));
        Context c = parent.getContext();
        TextView summary = label(c, "", 16f, SahlUI.TEXT, true);
        summary.setGravity(Gravity.CENTER);
        box.addView(summary, SahlUI.lp(box, 8));
        LinearLayout controls = row(c);
        TextView earlier = pill(c, "بداية أبكر", false);
        TextView later = pill(c, "نهاية أبعد", false);
        earlier.setOnClickListener(v -> {
            long start = Math.max(0, (long) num(m.get("start")) - 30);
            if (start < (long) num(m.get("end")))
                setTimeRange(box, minutesTime(start),
                             minutesTime(m.get("end")));
        });
        later.setOnClickListener(v -> {
            long end = Math.min(1439, (long) num(m.get("end")) + 30);
            if (end > (long) num(m.get("start")))
                setTimeRange(box, minutesTime(m.get("start")),
                             minutesTime(end));
        });
        LinearLayout.LayoutParams lp1 = weight();
        lp1.setMarginEnd(dp(c, 6));
        controls.addView(earlier, lp1);
        controls.addView(later, weight());
        box.addView(controls, SahlUI.lp(box, 6));
        m.put("__redraw", (Runnable) () -> {
            Map<String, Object> value = rangeValue(
                    (long) num(m.get("start")),
                    (long) num(m.get("end")));
            summary.setText(value.get("بداية") + " ← "
                    + value.get("نهاية") + "  ("
                    + value.get("دقائق") + " دقيقة)");
        });
        redraw(m);
        return box;
    }
    @SuppressWarnings("unchecked")
    public static Object timeRangeValue(Object view) {
        return new LinkedHashMap<>((Map<String, Object>) handle(
                view, "منتقي_نطاق_وقت", "قيمة_نطاق_وقت").get("value"));
    }
    public static Object setTimeRange(Object view, Object startRaw,
                                      Object endRaw) {
        Map<String, Object> m = handle(view, "منتقي_نطاق_وقت",
                                       "عين_نطاق_وقت");
        long[] range = parseRange(startRaw, endRaw);
        m.put("start", range[0]);
        m.put("end", range[1]);
        Map<String, Object> value = rangeValue(range[0], range[1]);
        if (!value.equals(m.get("value"))) {
            m.put("value", value);
            redraw(m);
            fire(m, new LinkedHashMap<>(value));
        }
        return new LinkedHashMap<>(value);
    }
    @SuppressWarnings("unchecked")
    public static Object timeRangeMinutes(Object view) {
        return ((Map<String, Object>) handle(
                view, "منتقي_نطاق_وقت", "مدة_نطاق_وقت")
                .get("value")).get("دقائق");
    }
    public static Object currencyPicker(ViewGroup parent,
                                        Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "منتقي_عملة");
        String code = a.length > 1
                ? text(a[1]).trim().toUpperCase() : "EGP";
        if (text(currencySymbol(code)).isEmpty())
            throw new RuntimeException(
                    "منتقي_عملة عملة مش معروفة «" + code + "»");
        LinearLayout box = card(parent, false);
        Map<String, Object> m = state(box);
        m.put("__ui43", "منتقي_عملة");
        m.put("title", text(a[0]));
        m.put("value", code);
        m.put("__cb", cb[0]);
        head(box, "apps", text(a[0]));
        LinearLayout dynamic = new LinearLayout(parent.getContext());
        dynamic.setOrientation(LinearLayout.VERTICAL);
        box.addView(dynamic, SahlUI.lp(box, 4));
        List<String> labels = new ArrayList<>();
        for (String[] cur : CURRENCIES)
            labels.add(cur[1] + " " + cur[2]);
        m.put("__redraw", (Runnable) () -> {
            dynamic.removeAllViews();
            int current = 0;
            for (int i = 0; i < CURRENCIES.length; i++)
                if (CURRENCIES[i][0].equals(m.get("value"))) current = i;
            java.util.Set<String> chosen =
                    new java.util.HashSet<>(
                            Collections.singletonList(labels.get(current)));
            chips(dynamic, labels, chosen, 3, labelText ->
                    setCurrencyPicker(box,
                            CURRENCIES[labels.indexOf(labelText)][0]));
        });
        redraw(m);
        return box;
    }
    public static Object currencyPickerValue(Object view) {
        return handle(view, "منتقي_عملة", "قيمة_عملة_منتقي")
                .get("value");
    }
    public static Object setCurrencyPicker(Object view, Object value) {
        Map<String, Object> m = handle(view, "منتقي_عملة",
                                       "عين_عملة_منتقي");
        String code = text(value).trim().toUpperCase();
        if (text(currencySymbol(code)).isEmpty())
            throw new RuntimeException(
                    "عين_عملة_منتقي عملة مش معروفة «" + code + "»");
        setValue(m, "value", code);
        return code;
    }
    public static Object currencyPickerSymbol(Object view) {
        return currencySymbol(currencyPickerValue(view));
    }
    public static Object percentInput(ViewGroup parent,
                                      Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 4, "حقل_نسبة");
        double lo = a.length > 2 ? num(a[2]) : 0;
        double hi = a.length > 3 ? num(a[3]) : 100;
        if (lo > hi) { double t = lo; lo = hi; hi = t; }
        Object value = clamp(a.length > 1 ? a[1] : lo, lo, hi);
        LinearLayout box = card(parent, false);
        Map<String, Object> m = state(box);
        m.put("__ui43", "حقل_نسبة");
        m.put("title", text(a[0]));
        m.put("value", value);
        m.put("minimum", norm(lo));
        m.put("maximum", norm(hi));
        m.put("__cb", cb[0]);
        head(box, "apps", text(a[0]));
        Context c = parent.getContext();
        TextView summary = label(c, "", 20f, SahlUI.ACCENT, true);
        summary.setGravity(Gravity.CENTER);
        box.addView(summary, SahlUI.lp(box, 6));
        SeekBar seek = new SeekBar(c);
        seek.setMax(1000);
        seek.setContentDescription(text(a[0]));
        box.addView(seek, SahlUI.lp(box, 4));
        final boolean[] syncing = {false};
        seek.setOnSeekBarChangeListener(
                new SeekBar.OnSeekBarChangeListener() {
            @Override public void onProgressChanged(SeekBar bar,
                    int progress, boolean fromUser) {
                if (!fromUser || syncing[0]) return;
                double min = num(m.get("minimum"));
                double max = num(m.get("maximum"));
                Object next = norm(Math.round(
                        (min + (max - min) * progress / 1000.0) * 10)
                        / 10.0);
                if (!next.equals(m.get("value"))) {
                    m.put("value", next);
                    summary.setText(text(next) + "%");
                    fire(m, next);
                }
            }
            @Override public void onStartTrackingTouch(SeekBar bar) { }
            @Override public void onStopTrackingTouch(SeekBar bar) { }
        });
        m.put("__redraw", (Runnable) () -> {
            double min = num(m.get("minimum"));
            double max = num(m.get("maximum"));
            double span = max - min;
            syncing[0] = true;
            seek.setProgress(span <= 0 ? 0 : (int) Math.round(
                    (num(m.get("value")) - min) / span * 1000));
            syncing[0] = false;
            summary.setText(text(m.get("value")) + "%");
        });
        redraw(m);
        return box;
    }
    public static Object percentInputValue(Object view) {
        return handle(view, "حقل_نسبة", "قيمة_نسبة_حقل").get("value");
    }
    public static Object setPercentInput(Object view, Object value) {
        Map<String, Object> m = handle(view, "حقل_نسبة",
                                       "عين_نسبة_حقل");
        Object next = clamp(value, num(m.get("minimum")),
                            num(m.get("maximum")));
        setValue(m, "value", next);
        return next;
    }
    public static Object percentInputFraction(Object view) {
        Map<String, Object> m = handle(view, "حقل_نسبة",
                                       "نسبة_عشرية_حقل");
        double span = num(m.get("maximum")) - num(m.get("minimum"));
        if (span <= 0) return 0L;
        return norm(Math.round((num(m.get("value"))
                - num(m.get("minimum"))) / span * 10000) / 10000.0);
    }
    public static Object hexColorInput(ViewGroup parent,
                                       Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "حقل_لون_ست_عشري");
        Object raw = a.length > 1 ? a[1] : "#256B57";
        String value = text(normalizeHex(raw));
        if (value.isEmpty()) throw new RuntimeException(
                "حقل_لون_ست_عشري لون مش صالح «" + text(raw) + "»");
        LinearLayout box = card(parent, false);
        Map<String, Object> m = state(box);
        m.put("__ui43", "حقل_لون_ست_عشري");
        m.put("title", text(a[0]));
        m.put("value", value);
        m.put("__cb", cb[0]);
        head(box, "palette", text(a[0]));
        Context c = parent.getContext();
        LinearLayout controls = row(c);
        View swatch = new View(c);
        int size = dp(c, 52);
        LinearLayout.LayoutParams swatchLp =
                new LinearLayout.LayoutParams(size, size);
        swatchLp.setMarginEnd(dp(c, 10));
        controls.addView(swatch, swatchLp);
        EditText field = new EditText(c);
        field.setText(value);
        field.setSingleLine(true);
        field.setTextSize(16f * SahlUI.FONT_SCALE);
        field.setTextColor(SahlUI.TEXT);
        field.setTypeface(SahlUI.font(false));
        field.setInputType(InputType.TYPE_CLASS_TEXT
                | InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        field.setBackground(bg(c, SahlUI.SURFACE_HIGH, 16));
        field.setPadding(dp(c, 14), dp(c, 10), dp(c, 14), dp(c, 10));
        field.setContentDescription(text(a[0]));
        controls.addView(field, weight());
        box.addView(controls, SahlUI.lp(box, 8));
        TextView status = label(c, "", 12.5f, SahlUI.TEXT_DIM, false);
        box.addView(status, SahlUI.lp(box, 4));
        final boolean[] syncing = {false};
        Runnable paint = () -> {
            GradientDrawable g = SahlUI.rounded(
                    Color.parseColor(text(m.get("value"))), 16, c);
            g.setStroke(dp(c, 1), SahlUI.OUTLINE);
            swatch.setBackground(g);
            status.setText("لون صالح: " + m.get("value"));
        };
        field.addTextChangedListener(new TextWatcher() {
            @Override public void beforeTextChanged(CharSequence s,
                    int start, int count, int after) { }
            @Override public void onTextChanged(CharSequence s,
                    int start, int before, int count) { }
            @Override public void afterTextChanged(Editable s) {
                if (syncing[0]) return;
                String next = text(normalizeHex(s.toString()));
                if (next.isEmpty()) {
                    status.setText("اكتب لوناً مثل #256B57");
                    return;
                }
                if (!next.equals(m.get("value"))) {
                    m.put("value", next);
                    paint.run();
                    fire(m, next);
                }
            }
        });
        m.put("__redraw", (Runnable) () -> {
            syncing[0] = true;
            field.setText(text(m.get("value")));
            field.setSelection(field.getText().length());
            syncing[0] = false;
            paint.run();
        });
        paint.run();
        return box;
    }
    public static Object hexColorValue(Object view) {
        return handle(view, "حقل_لون_ست_عشري", "قيمة_لون_ست")
                .get("value");
    }
    public static Object setHexColor(Object view, Object value) {
        Map<String, Object> m = handle(view, "حقل_لون_ست_عشري",
                                       "عين_لون_ست");
        String next = text(normalizeHex(value));
        if (next.isEmpty()) throw new RuntimeException(
                "عين_لون_ست لون مش صالح «" + text(value) + "»");
        setValue(m, "value", next);
        return next;
    }
    public static Object hexColorValid(Object view) {
        return isValidHex(hexColorValue(view));
    }
    public static Object iconPicker(ViewGroup parent, Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 3, "منتقي_أيقونة");
        List<String> icons = new ArrayList<>(Arrays.asList(DEFAULT_ICONS));
        if (a.length > 1 && a[1] != null) {
            icons = new ArrayList<>();
            for (Object raw : items(a[1], 2, 24, "منتقي_أيقونة")) {
                String name = text(raw).trim();
                if (name.isEmpty() || icons.contains(name))
                    throw new RuntimeException("أيقونة فاضية أو مكررة");
                icons.add(name);
            }
        }
        String selected = a.length > 2 ? text(a[2]) : icons.get(0);
        if (!icons.contains(selected)) throw new RuntimeException(
                "أيقونة مش موجودة «" + selected + "»");
        LinearLayout box = card(parent, false);
        Map<String, Object> m = state(box);
        m.put("__ui43", "منتقي_أيقونة");
        m.put("title", text(a[0]));
        m.put("icons", icons);
        m.put("value", selected);
        m.put("__cb", cb[0]);
        head(box, "apps", text(a[0]));
        LinearLayout dynamic = new LinearLayout(parent.getContext());
        dynamic.setOrientation(LinearLayout.VERTICAL);
        box.addView(dynamic, SahlUI.lp(box, 4));
        final List<String> iconList = icons;
        m.put("__redraw", (Runnable) () -> {
            dynamic.removeAllViews();
            Context c = dynamic.getContext();
            LinearLayout current = null;
            for (int i = 0; i < iconList.size(); i++) {
                if (i % 6 == 0) {
                    current = row(c);
                    dynamic.addView(current, SahlUI.lp(dynamic, 6));
                }
                String name = iconList.get(i);
                LinearLayout cell = new LinearLayout(c);
                cell.setOrientation(LinearLayout.VERTICAL);
                cell.setGravity(Gravity.CENTER);
                cell.setPadding(dp(c, 6), dp(c, 8), dp(c, 6), dp(c, 8));
                boolean chosen = name.equals(m.get("value"));
                cell.setBackground(bg(c, chosen
                        ? SahlUI.ACCENT_SOFT : SahlUI.SURFACE_HIGH, 16));
                cell.setClickable(true);
                cell.setFocusable(true);
                cell.setContentDescription(name.replace('_', ' '));
                cell.addView(icon(c, name, 26,
                        chosen ? SahlUI.ACCENT : SahlUI.TEXT_DIM));
                cell.setOnClickListener(v -> setIconPicker(box, name));
                LinearLayout.LayoutParams lp = weight();
                lp.setMarginEnd(dp(c, 6));
                current.addView(cell, lp);
            }
        });
        redraw(m);
        return box;
    }
    public static Object iconPickerValue(Object view) {
        return handle(view, "منتقي_أيقونة", "قيمة_أيقونة_منتقي")
                .get("value");
    }
    @SuppressWarnings("unchecked")
    public static Object setIconPicker(Object view, Object value) {
        Map<String, Object> m = handle(view, "منتقي_أيقونة",
                                       "عين_أيقونة_منتقي");
        List<String> icons = (List<String>) m.get("icons");
        String next = icons.get(indexOf(icons, value, "أيقونة"));
        setValue(m, "value", next);
        return next;
    }

    // ---------------- زجاج ----------------
    public static Object glassToolbar(ViewGroup parent,
                                      Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "شريط_أدوات_زجاجي");
        List<Map<String, Object>> actions =
                validateActions(a[0], 2, 6, "شريط_أدوات_زجاجي");
        LinearLayout box = card(parent, true);
        Map<String, Object> m = state(box);
        m.put("__ui43", "شريط_أدوات_زجاجي");
        m.put("actions", actions);
        m.put("value", "");
        m.put("__cb", cb[0]);
        LinearLayout dynamic = new LinearLayout(parent.getContext());
        dynamic.setOrientation(LinearLayout.VERTICAL);
        box.addView(dynamic, SahlUI.lp(box, 2));
        m.put("__redraw", (Runnable) () -> {
            dynamic.removeAllViews();
            Context c = dynamic.getContext();
            LinearLayout tools = row(c);
            for (Map<String, Object> action : actions) {
                String title = text(action.get("عنوان"));
                LinearLayout cell = new LinearLayout(c);
                cell.setOrientation(LinearLayout.VERTICAL);
                cell.setGravity(Gravity.CENTER);
                cell.setPadding(dp(c, 4), dp(c, 8), dp(c, 4), dp(c, 8));
                boolean chosen = title.equals(m.get("value"));
                cell.setBackground(bg(c, chosen
                        ? SahlUI.ACCENT_SOFT : 0x66FFFFFF, 18));
                cell.setClickable(true);
                cell.setFocusable(true);
                cell.setContentDescription(title);
                cell.addView(icon(c, text(action.get("أيقونة")), 24,
                        chosen ? SahlUI.ACCENT : SahlUI.TEXT));
                TextView caption = label(c, title, 11.5f,
                        SahlUI.TEXT, chosen);
                caption.setGravity(Gravity.CENTER);
                cell.addView(caption);
                cell.setOnClickListener(v -> pressGlassToolbar(box, title));
                LinearLayout.LayoutParams lp = weight();
                lp.setMarginEnd(dp(c, 6));
                tools.addView(cell, lp);
            }
            dynamic.addView(tools, SahlUI.lp(dynamic, 2));
        });
        redraw(m);
        return box;
    }
    public static Object glassToolbarValue(Object view) {
        return handle(view, "شريط_أدوات_زجاجي", "قيمة_أدوات_زجاجية")
                .get("value");
    }
    @SuppressWarnings("unchecked")
    public static Object pressGlassToolbar(Object view, Object value) {
        Map<String, Object> m = handle(view, "شريط_أدوات_زجاجي",
                                       "اضغط_أداة_زجاجية");
        List<Map<String, Object>> actions =
                (List<Map<String, Object>>) m.get("actions");
        String title = text(actions.get(indexOf(
                titlesOf(actions, "عنوان"), value, "أداة زجاجية"))
                .get("عنوان"));
        m.put("value", title);
        redraw(m);
        fire(m, title);
        return title;
    }
    public static Object glassNotificationList(ViewGroup parent,
                                               Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "قائمة_إشعارات_زجاجية");
        List<Map<String, Object>> items = validateNotifications(a[0]);
        LinearLayout box = card(parent, true);
        Map<String, Object> m = state(box);
        m.put("__ui43", "قائمة_إشعارات_زجاجية");
        m.put("items", items);
        m.put("__cb", cb[0]);
        head(box, "notifications", "الإشعارات");
        LinearLayout dynamic = new LinearLayout(parent.getContext());
        dynamic.setOrientation(LinearLayout.VERTICAL);
        box.addView(dynamic, SahlUI.lp(box, 4));
        m.put("__redraw", (Runnable) () -> {
            dynamic.removeAllViews();
            Context c = dynamic.getContext();
            for (Map<String, Object> item : items) {
                boolean read = Boolean.TRUE.equals(item.get("مقروء"));
                LinearLayout line = row(c);
                line.setPadding(dp(c, 10), dp(c, 10),
                                dp(c, 10), dp(c, 10));
                line.setBackground(bg(c, read
                        ? 0x55FFFFFF : SahlUI.ACCENT_SOFT, 18));
                line.setClickable(true);
                line.setFocusable(true);
                line.setContentDescription(text(item.get("عنوان")));
                line.addView(icon(c, text(item.get("أيقونة")), 22,
                        read ? SahlUI.TEXT_DIM : SahlUI.ACCENT));
                LinearLayout texts = new LinearLayout(c);
                texts.setOrientation(LinearLayout.VERTICAL);
                LinearLayout.LayoutParams tlp = weight();
                tlp.setMarginStart(dp(c, 10));
                texts.addView(label(c, text(item.get("عنوان")), 14.5f,
                        SahlUI.TEXT, !read));
                if (!text(item.get("نص")).isEmpty())
                    texts.addView(label(c, text(item.get("نص")), 12.5f,
                            SahlUI.TEXT_DIM, false));
                line.addView(texts, tlp);
                if (!text(item.get("وقت")).isEmpty())
                    line.addView(label(c, text(item.get("وقت")), 11.5f,
                            SahlUI.TEXT_DIM, false));
                if (!read) {
                    View dot = new View(c);
                    int size = dp(c, 9);
                    LinearLayout.LayoutParams dlp =
                            new LinearLayout.LayoutParams(size, size);
                    dlp.setMarginStart(dp(c, 8));
                    dot.setBackground(SahlUI.rounded(
                            PALETTE[0], 999, c));
                    line.addView(dot, dlp);
                }
                String title = text(item.get("عنوان"));
                line.setOnClickListener(v ->
                        markNotificationRead(box, title));
                dynamic.addView(line, SahlUI.lp(dynamic, 6));
            }
        });
        redraw(m);
        return box;
    }
    @SuppressWarnings("unchecked")
    private static List<Map<String, Object>> notificationItems(
            Object view, String name) {
        return (List<Map<String, Object>>) handle(
                view, "قائمة_إشعارات_زجاجية", name).get("items");
    }
    public static Object glassNotificationsValue(Object view) {
        return copyMaps(notificationItems(view,
                                          "قيمة_إشعارات_زجاجية"));
    }
    public static Object markNotificationRead(Object view,
                                              Object value) {
        Map<String, Object> m = handle(view, "قائمة_إشعارات_زجاجية",
                                       "علم_إشعار_مقروء");
        List<Map<String, Object>> items =
                notificationItems(view, "علم_إشعار_مقروء");
        int index = indexOf(titlesOf(items, "عنوان"), value, "إشعار");
        if (!Boolean.TRUE.equals(items.get(index).get("مقروء"))) {
            items.get(index).put("مقروء", true);
            redraw(m);
            fire(m, copyMaps(items));
        }
        return copyMaps(items);
    }
    public static Object markAllNotificationsRead(Object view) {
        Map<String, Object> m = handle(view, "قائمة_إشعارات_زجاجية",
                                       "علم_كل_إشعارات_مقروءة");
        List<Map<String, Object>> items =
                notificationItems(view, "علم_كل_إشعارات_مقروءة");
        boolean changed = false;
        for (Map<String, Object> item : items)
            if (!Boolean.TRUE.equals(item.get("مقروء"))) {
                item.put("مقروء", true);
                changed = true;
            }
        if (changed) {
            redraw(m);
            fire(m, copyMaps(items));
        }
        return copyMaps(items);
    }
    public static Object glassNotificationsUnread(Object view) {
        long unread = 0;
        for (Map<String, Object> item : notificationItems(
                view, "عدد_إشعارات_جديدة"))
            if (!Boolean.TRUE.equals(item.get("مقروء"))) unread++;
        return unread;
    }
    private static Map<String, Object> productValue(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("سعر", m.get("price"));
        out.put("صورة", m.get("image"));
        out.put("تقييم", m.get("rating"));
        out.put("مفضلة", m.get("favorite"));
        return out;
    }
    public static Object glassProductCard(ViewGroup parent,
                                          Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 2, 4, "بطاقة_منتج_زجاجية");
        double price = num(a[1]);
        if (price < 0) throw new RuntimeException(
                "سعر المنتج ماينفعش يكون سالباً");
        LinearLayout box = card(parent, true);
        Map<String, Object> m = state(box);
        m.put("__ui43", "بطاقة_منتج_زجاجية");
        m.put("name", text(a[0]));
        m.put("price", norm(price));
        m.put("image", a.length > 2 ? text(a[2]) : "");
        m.put("rating", a.length > 3 ? clamp(a[3], 0, 5) : 0L);
        m.put("favorite", false);
        m.put("__cb", cb[0]);
        LinearLayout dynamic = new LinearLayout(parent.getContext());
        dynamic.setOrientation(LinearLayout.VERTICAL);
        box.addView(dynamic, SahlUI.lp(box, 2));
        m.put("__redraw", (Runnable) () -> {
            dynamic.removeAllViews();
            Context c = dynamic.getContext();
            Bitmap bitmap = assetBitmap(text(m.get("image")));
            if (bitmap != null) {
                ImageView image = new ImageView(c);
                image.setImageBitmap(bitmap);
                image.setScaleType(ImageView.ScaleType.CENTER_CROP);
                image.setContentDescription(text(m.get("name")));
                dynamic.addView(image, new LinearLayout.LayoutParams(
                        ViewGroup.LayoutParams.MATCH_PARENT, dp(c, 170)));
            }
            LinearLayout line = row(c);
            LinearLayout texts = new LinearLayout(c);
            texts.setOrientation(LinearLayout.VERTICAL);
            texts.addView(label(c, text(m.get("name")), 16f,
                    SahlUI.TEXT, true));
            texts.addView(label(c, text(m.get("price")) + " ج.م"
                    + "  ·  تقييم " + text(m.get("rating"))
                    + " من 5", 13f, SahlUI.TEXT_DIM, false));
            line.addView(texts, weight());
            boolean favorite = Boolean.TRUE.equals(m.get("favorite"));
            TextView heart = pill(c, favorite ? "في المفضلة" : "مفضلة",
                                  favorite);
            heart.setOnClickListener(v -> toggleProductFavorite(box));
            line.addView(heart);
            dynamic.addView(line, SahlUI.lp(dynamic, 8));
        });
        redraw(m);
        return box;
    }
    public static Object glassProductValue(Object view) {
        return productValue(handle(view, "بطاقة_منتج_زجاجية",
                                   "قيمة_منتج_زجاجي"));
    }
    public static Object toggleProductFavorite(Object view) {
        Map<String, Object> m = handle(view, "بطاقة_منتج_زجاجية",
                                       "بدل_مفضلة_منتج");
        boolean next = !Boolean.TRUE.equals(m.get("favorite"));
        m.put("favorite", next);
        redraw(m);
        fire(m, next);
        return next;
    }
    public static Object setProductPrice(Object view, Object value) {
        Map<String, Object> m = handle(view, "بطاقة_منتج_زجاجية",
                                       "عين_سعر_منتج");
        double price = num(value);
        if (price < 0) throw new RuntimeException(
                "سعر المنتج ماينفعش يكون سالباً");
        if (!norm(price).equals(m.get("price"))) {
            m.put("price", norm(price));
            redraw(m);
            fire(m, productValue(m));
        }
        return productValue(m);
    }
    public static Object glassCategoryGrid(ViewGroup parent,
                                           Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "شبكة_فئات_زجاجية");
        List<Map<String, Object>> categories = validateCategories(a[0]);
        List<String> titles = titlesOf(categories, "عنوان");
        String current = a.length > 1
                ? titles.get(indexOf(titles, a[1], "فئة"))
                : titles.get(0);
        LinearLayout box = card(parent, true);
        Map<String, Object> m = state(box);
        m.put("__ui43", "شبكة_فئات_زجاجية");
        m.put("categories", categories);
        m.put("value", current);
        m.put("__cb", cb[0]);
        head(box, "apps", "الفئات");
        LinearLayout dynamic = new LinearLayout(parent.getContext());
        dynamic.setOrientation(LinearLayout.VERTICAL);
        box.addView(dynamic, SahlUI.lp(box, 4));
        m.put("__redraw", (Runnable) () -> {
            dynamic.removeAllViews();
            Context c = dynamic.getContext();
            LinearLayout currentRow = null;
            for (int i = 0; i < categories.size(); i++) {
                if (i % 3 == 0) {
                    currentRow = row(c);
                    dynamic.addView(currentRow,
                                    SahlUI.lp(dynamic, 6));
                }
                Map<String, Object> category = categories.get(i);
                String title = text(category.get("عنوان"));
                boolean chosen = title.equals(m.get("value"));
                LinearLayout cell = new LinearLayout(c);
                cell.setOrientation(LinearLayout.VERTICAL);
                cell.setGravity(Gravity.CENTER);
                cell.setPadding(dp(c, 6), dp(c, 12),
                                dp(c, 6), dp(c, 12));
                cell.setBackground(bg(c, chosen
                        ? SahlUI.ACCENT_SOFT : 0x66FFFFFF, 20));
                cell.setClickable(true);
                cell.setFocusable(true);
                cell.setContentDescription(title);
                cell.addView(icon(c, text(category.get("أيقونة")), 26,
                        chosen ? SahlUI.ACCENT : SahlUI.TEXT_DIM));
                TextView caption = label(c, title, 13f,
                        SahlUI.TEXT, chosen);
                caption.setGravity(Gravity.CENTER);
                cell.addView(caption);
                if (num(category.get("عدد")) > 0) {
                    TextView count = label(c,
                            text(category.get("عدد")) + " عنصر",
                            11.5f, SahlUI.TEXT_DIM, false);
                    count.setGravity(Gravity.CENTER);
                    cell.addView(count);
                }
                cell.setOnClickListener(v -> setGlassCategory(box, title));
                LinearLayout.LayoutParams lp = weight();
                lp.setMarginEnd(dp(c, 6));
                currentRow.addView(cell, lp);
            }
        });
        redraw(m);
        return box;
    }
    public static Object glassCategoryValue(Object view) {
        return handle(view, "شبكة_فئات_زجاجية", "قيمة_فئات_زجاجية")
                .get("value");
    }
    @SuppressWarnings("unchecked")
    public static Object setGlassCategory(Object view, Object value) {
        Map<String, Object> m = handle(view, "شبكة_فئات_زجاجية",
                                       "عين_فئة_زجاجية");
        List<String> titles = titlesOf(
                (List<Map<String, Object>>) m.get("categories"),
                "عنوان");
        String next = titles.get(indexOf(titles, value, "فئة"));
        setValue(m, "value", next);
        return next;
    }
    private static Map<String, Object> eventValue(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("موعد", m.get("date"));
        out.put("مكان", m.get("place"));
        out.put("حضور", m.get("attendees"));
        out.put("سأحضر", m.get("attending"));
        return out;
    }
    public static Object glassEventCard(ViewGroup parent,
                                        Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 3, 4, "بطاقة_حدث_زجاجية");
        long attendees = a.length > 3 ? (long) num(a[3]) : 0;
        if (attendees < 0) throw new RuntimeException(
                "عدد الحضور ماينفعش يكون سالباً");
        LinearLayout box = card(parent, true);
        Map<String, Object> m = state(box);
        m.put("__ui43", "بطاقة_حدث_زجاجية");
        m.put("name", text(a[0]));
        m.put("date", text(a[1]));
        m.put("place", text(a[2]));
        m.put("attendees", attendees);
        m.put("attending", false);
        m.put("__cb", cb[0]);
        LinearLayout dynamic = new LinearLayout(parent.getContext());
        dynamic.setOrientation(LinearLayout.VERTICAL);
        box.addView(dynamic, SahlUI.lp(box, 2));
        m.put("__redraw", (Runnable) () -> {
            dynamic.removeAllViews();
            Context c = dynamic.getContext();
            LinearLayout line = row(c);
            line.addView(icon(c, "schedule", 26, SahlUI.ACCENT));
            LinearLayout texts = new LinearLayout(c);
            texts.setOrientation(LinearLayout.VERTICAL);
            LinearLayout.LayoutParams tlp = weight();
            tlp.setMarginStart(dp(c, 10));
            texts.addView(label(c, text(m.get("name")), 16f,
                    SahlUI.TEXT, true));
            texts.addView(label(c, text(m.get("date")) + "  ·  "
                    + text(m.get("place")), 13f,
                    SahlUI.TEXT_DIM, false));
            texts.addView(label(c, text(m.get("attendees"))
                    + " هيحضروا", 12.5f, SahlUI.TEXT_DIM, false));
            line.addView(texts, tlp);
            boolean attending = Boolean.TRUE.equals(m.get("attending"));
            TextView join = pill(c, attending ? "سأحضر" : "احضر",
                                 attending);
            join.setOnClickListener(v -> toggleEventAttendance(box));
            line.addView(join);
            dynamic.addView(line, SahlUI.lp(dynamic, 2));
        });
        redraw(m);
        return box;
    }
    public static Object glassEventValue(Object view) {
        return eventValue(handle(view, "بطاقة_حدث_زجاجية",
                                 "قيمة_حدث_زجاجي"));
    }
    public static Object toggleEventAttendance(Object view) {
        Map<String, Object> m = handle(view, "بطاقة_حدث_زجاجية",
                                       "بدل_حضور_حدث");
        boolean next = !Boolean.TRUE.equals(m.get("attending"));
        m.put("attending", next);
        m.put("attendees", (long) num(m.get("attendees"))
                + (next ? 1 : -1));
        redraw(m);
        fire(m, next);
        return next;
    }
    public static Object glassChatList(ViewGroup parent,
                                       Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "قائمة_محادثات_زجاجية");
        List<Map<String, Object>> chats = validateChats(a[0]);
        LinearLayout box = card(parent, true);
        Map<String, Object> m = state(box);
        m.put("__ui43", "قائمة_محادثات_زجاجية");
        m.put("chats", chats);
        m.put("value", "");
        m.put("__cb", cb[0]);
        head(box, "send", "المحادثات");
        LinearLayout dynamic = new LinearLayout(parent.getContext());
        dynamic.setOrientation(LinearLayout.VERTICAL);
        box.addView(dynamic, SahlUI.lp(box, 4));
        m.put("__redraw", (Runnable) () -> {
            dynamic.removeAllViews();
            Context c = dynamic.getContext();
            for (Map<String, Object> chat : chats) {
                String name = text(chat.get("اسم"));
                long unread = (long) num(chat.get("غير_مقروء"));
                LinearLayout line = row(c);
                line.setPadding(dp(c, 10), dp(c, 10),
                                dp(c, 10), dp(c, 10));
                line.setBackground(bg(c, name.equals(m.get("value"))
                        ? SahlUI.ACCENT_SOFT : 0x55FFFFFF, 18));
                line.setClickable(true);
                line.setFocusable(true);
                line.setContentDescription(name);
                Bitmap bitmap = assetBitmap(text(chat.get("صورة")));
                if (bitmap != null) {
                    ImageView avatar = new ImageView(c);
                    avatar.setImageBitmap(bitmap);
                    avatar.setScaleType(ImageView.ScaleType.CENTER_CROP);
                    int size = dp(c, 46);
                    avatar.setLayoutParams(
                            new LinearLayout.LayoutParams(size, size));
                    line.addView(avatar);
                } else {
                    TextView initial = label(c,
                            name.isEmpty() ? "؟"
                                    : name.substring(0, 1),
                            17f, SahlUI.ON_ACCENT, true);
                    initial.setGravity(Gravity.CENTER);
                    int size = dp(c, 46);
                    initial.setLayoutParams(
                            new LinearLayout.LayoutParams(size, size));
                    initial.setBackground(SahlUI.rounded(
                            PALETTE[0], 999, c));
                    line.addView(initial);
                }
                LinearLayout texts = new LinearLayout(c);
                texts.setOrientation(LinearLayout.VERTICAL);
                LinearLayout.LayoutParams tlp = weight();
                tlp.setMarginStart(dp(c, 10));
                texts.addView(label(c, name, 14.5f, SahlUI.TEXT,
                        unread > 0));
                if (!text(chat.get("رسالة")).isEmpty())
                    texts.addView(label(c, text(chat.get("رسالة")),
                            12.5f, SahlUI.TEXT_DIM, false));
                line.addView(texts, tlp);
                LinearLayout meta = new LinearLayout(c);
                meta.setOrientation(LinearLayout.VERTICAL);
                meta.setGravity(Gravity.CENTER);
                if (!text(chat.get("وقت")).isEmpty())
                    meta.addView(label(c, text(chat.get("وقت")), 11.5f,
                            SahlUI.TEXT_DIM, false));
                if (unread > 0) {
                    TextView badge = label(c, text(unread), 11.5f,
                            SahlUI.ON_ACCENT, true);
                    badge.setGravity(Gravity.CENTER);
                    badge.setMinWidth(dp(c, 24));
                    badge.setMinHeight(dp(c, 24));
                    badge.setBackground(SahlUI.rounded(
                            PALETTE[0], 999, c));
                    meta.addView(badge);
                }
                line.addView(meta);
                line.setOnClickListener(v -> openGlassChat(box, name));
                dynamic.addView(line, SahlUI.lp(dynamic, 6));
            }
        });
        redraw(m);
        return box;
    }
    public static Object glassChatsValue(Object view) {
        return handle(view, "قائمة_محادثات_زجاجية",
                      "قيمة_محادثات_زجاجية").get("value");
    }
    @SuppressWarnings("unchecked")
    public static Object openGlassChat(Object view, Object value) {
        Map<String, Object> m = handle(view, "قائمة_محادثات_زجاجية",
                                       "افتح_محادثة_زجاجية");
        List<Map<String, Object>> chats =
                (List<Map<String, Object>>) m.get("chats");
        int index = indexOf(titlesOf(chats, "اسم"), value, "محادثة");
        chats.get(index).put("غير_مقروء", 0L);
        String name = text(chats.get(index).get("اسم"));
        m.put("value", name);
        redraw(m);
        fire(m, name);
        return name;
    }
    @SuppressWarnings("unchecked")
    public static Object glassChatsUnread(Object view) {
        long total = 0;
        for (Map<String, Object> chat
                : (List<Map<String, Object>>) handle(
                        view, "قائمة_محادثات_زجاجية",
                        "مجموع_غير_مقروء").get("chats"))
            total += (long) num(chat.get("غير_مقروء"));
        return total;
    }
}
