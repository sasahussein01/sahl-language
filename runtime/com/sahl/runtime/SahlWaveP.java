package com.sahl.runtime;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.RippleDrawable;
import android.text.Editable;
import android.text.InputType;
import android.text.TextWatcher;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.TextView;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

/**
 * موجة P — أندرويد وتصميم: سانكي ومساحات شجرية وقطبي ومصفوفة
 * ارتباط (Canvas)، تدرج وخط قراءة وتباعد وإحداثيات وبوصلة وسرعة
 * تشغيل، رسم حر باللمس وملاحظة منسقة ومقاعد وجدول حصص وطابور
 * ومزاد وأهداف أسبوعية وعادة ووجبات ومباراة. نفس دلالات wave_p.py.
 * حدود: الطابور والمزاد والمباراة والجدول والوجبات حالة وردود من
 * بيانات معطاة، مش خدمة حجز ولا مزاد ولا بث ولا تقويم نظام؛
 * الإحداثيات والبوصلة قيم معطاة ومحسوبة، مش GPS ولا حساس.
 */
public final class SahlWaveP {
    private SahlWaveP() {}

    private static final int[] PALETTE = {
        0xFF256B57, 0xFF4E8A74, 0xFF8A6D3B, 0xFF2C6E7F,
        0xFF7FB894, 0xFFB08968, 0xFF5B7A6F, 0xFF9C7B54,
        0xFF3E7D66, 0xFF6B8E7B, 0xFFA67C52, 0xFF466D7A};
    private static final String[] WEEKDAYS = {
        "السبت", "الأحد", "الاثنين", "الثلاثاء",
        "الأربعاء", "الخميس", "الجمعة"};
    private static final double[] SPEEDS =
        {0.5, 0.75, 1, 1.25, 1.5, 2};
    private static final double[] SPACINGS =
        {1, 1.15, 1.3, 1.5, 1.8};
    private static final String[] DIRECTIONS = {
        "شمال", "شمال شرق", "شرق", "جنوب شرق",
        "جنوب", "جنوب غرب", "غرب", "شمال غرب"};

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
    private static Object round(double v, int places) {
        double factor = Math.pow(10, places);
        double sign = v < 0 ? -1 : 1;
        return norm(sign * Math.floor(Math.abs(v) * factor + 0.5)
                / factor);
    }
    private static Object round1(double v) { return round(v, 1); }
    private static Object round2(double v) { return round(v, 2); }
    private static Object round3(double v) { return round(v, 3); }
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
            if (kind.equals(m.get("__uiP"))) return m;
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
    private interface Builder { void build(LinearLayout dyn); }
    private interface Click { void on(int index); }
    private static void redraw(Map<String, Object> m) {
        Object dyn = m.get("__dyn");
        Object builder = m.get("__builder");
        if (dyn instanceof LinearLayout && builder instanceof Builder) {
            LinearLayout box = (LinearLayout) dyn;
            box.removeAllViews();
            ((Builder) builder).build(box);
        }
        Object chart = m.get("__chart");
        if (chart instanceof View) ((View) chart).invalidate();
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
        b.setPadding(dp(c, 12), dp(c, 8), dp(c, 12), dp(c, 8));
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
    private static List<Object> copyMaps(
            List<Map<String, Object>> items) {
        List<Object> out = new ArrayList<>();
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
    @SuppressWarnings("unchecked")
    private static List<Map<String, Object>> maps(
            Map<String, Object> m, String key) {
        return (List<Map<String, Object>>) m.get(key);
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
    private static LinearLayout shell(ViewGroup parent,
                                      Map<String, Object> m,
                                      String iconName, String title,
                                      boolean glass, Builder builder) {
        LinearLayout box = card(parent, glass);
        box.setTag(m);
        head(box, iconName, title);
        LinearLayout dyn = new LinearLayout(parent.getContext());
        dyn.setOrientation(LinearLayout.VERTICAL);
        box.addView(dyn, SahlUI.lp(box, 4));
        m.put("__dyn", dyn);
        m.put("__builder", builder);
        builder.build(dyn);
        return box;
    }
    private static void chips(LinearLayout box, List<String> titles,
                              Set<String> selected, int perRow,
                              Click click) {
        Context c = box.getContext();
        LinearLayout current = null;
        for (int i = 0; i < titles.size(); i++) {
            if (i % perRow == 0) {
                current = row(c);
                box.addView(current, SahlUI.lp(box, 6));
            }
            final int index = i;
            TextView chip = pill(c, titles.get(i),
                    selected.contains(titles.get(i)));
            LinearLayout.LayoutParams lp = weight();
            lp.setMarginEnd(dp(c, 6));
            chip.setOnClickListener(v -> click.on(index));
            current.addView(chip, lp);
        }
    }
    private static void itemRow(LinearLayout box, String title,
                                String subtitle, String action,
                                Runnable onAction) {
        Context c = box.getContext();
        LinearLayout r = row(c);
        r.setPadding(dp(c, 12), dp(c, 8), dp(c, 12), dp(c, 8));
        r.setBackground(bg(c, SahlUI.SURFACE_HIGH, 16));
        LinearLayout texts = new LinearLayout(c);
        texts.setOrientation(LinearLayout.VERTICAL);
        texts.addView(label(c, title, 14f, SahlUI.TEXT, true));
        if (subtitle != null && !subtitle.isEmpty())
            texts.addView(label(c, subtitle, 12.5f,
                    SahlUI.TEXT_DIM, false));
        r.addView(texts, weight());
        if (action != null) {
            TextView b = pill(c, action, false);
            b.setOnClickListener(v -> onAction.run());
            r.addView(b);
        }
        box.addView(r, SahlUI.lp(box, 6));
    }
    private static void note(LinearLayout box, String s) {
        TextView t = label(box.getContext(), s, 13f,
                SahlUI.TEXT_DIM, false);
        box.addView(t, SahlUI.lp(box, 6));
    }
    private static double snap(double value, double[] options) {
        double best = options[0];
        for (double o : options)
            if (Math.abs(o - value) < Math.abs(best - value)) best = o;
        return best;
    }
    private static String normalizeHex(Object value) {
        String t = text(value).trim();
        if (!t.matches("#?[0-9A-Fa-f]{3}([0-9A-Fa-f]{3})?"))
            return "";
        String digits = t.replace("#", "").toUpperCase(Locale.US);
        if (digits.length() == 3) {
            StringBuilder sb = new StringBuilder();
            for (char ch : digits.toCharArray())
                sb.append(ch).append(ch);
            digits = sb.toString();
        }
        return "#" + digits;
    }
    private static List<Object> items(Object value, int lo, int hi,
                                      String label) {
        List<Object> list = listOf(value);
        if (list == null || list.size() < lo || list.size() > hi)
            throw new RuntimeException(
                    label + " بياخد من " + lo + " لـ" + hi + " عنصراً");
        return list;
    }
    private static List<Map<String, Object>> titled(
            Object value, int lo, int hi, String label) {
        List<Map<String, Object>> out = new ArrayList<>();
        Set<String> titles = new HashSet<>();
        for (Object item : items(value, lo, hi, label)) {
            String title;
            double amount;
            Map<String, Object> map = mapOf(item);
            List<Object> pair = listOf(item);
            if (map != null) {
                title = text(getAny(map, "عنوان", "title"));
                amount = num(getAny(map, "قيمة", "value"));
            } else if (pair != null && pair.size() >= 2) {
                title = text(pair.get(0));
                amount = num(pair.get(1));
            } else {
                throw new RuntimeException(
                        "عنصر " + label + " لازم {عنوان، قيمة}");
            }
            if (title.isEmpty() || !titles.add(title))
                throw new RuntimeException(
                        "عنصر " + label + " من غير عنوان أو عنوانه مكرر");
            if (amount < 0)
                throw new RuntimeException(
                        "قيم " + label + " ماينفعش تكون سالبة");
            Map<String, Object> row = new LinkedHashMap<>();
            row.put("عنوان", title);
            row.put("قيمة", norm(amount));
            out.add(row);
        }
        double total = 0;
        for (Map<String, Object> r : out) total += num(r.get("قيمة"));
        if (total <= 0)
            throw new RuntimeException(
                    label + " مجموع قيمه لازم يكون موجباً");
        return out;
    }

    // ---------------- تحقق ودوال نقية ----------------
    private static List<Map<String, Object>> validateSankey(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        Set<String> seen = new HashSet<>();
        for (Object item : items(value, 2, 12, "رسم_سانكي")) {
            String src, dst;
            double amount;
            Map<String, Object> map = mapOf(item);
            List<Object> triple = listOf(item);
            if (map != null) {
                src = text(getAny(map, "من", "from"));
                dst = text(getAny(map, "إلى", "to"));
                amount = num(getAny(map, "قيمة", "value"));
            } else if (triple != null && triple.size() >= 3) {
                src = text(triple.get(0));
                dst = text(triple.get(1));
                amount = num(triple.get(2));
            } else {
                throw new RuntimeException(
                        "عنصر رسم_سانكي لازم {من، إلى، قيمة}");
            }
            if (src.isEmpty() || dst.isEmpty() || src.equals(dst))
                throw new RuntimeException(
                        "تدفق رسم_سانكي لازم من وإلى مختلفين");
            if (amount <= 0)
                throw new RuntimeException(
                        "قيمة تدفق رسم_سانكي لازم تكون موجبة");
            if (!seen.add(src + "\u0000" + dst))
                throw new RuntimeException(
                        "تدفق رسم_سانكي مكرر «" + src + " ← " + dst + "»");
            Map<String, Object> row = new LinkedHashMap<>();
            row.put("من", src);
            row.put("إلى", dst);
            row.put("قيمة", norm(amount));
            out.add(row);
        }
        double total = 0;
        for (Map<String, Object> r : out) total += num(r.get("قيمة"));
        for (Map<String, Object> r : out)
            r.put("نسبة", round1(num(r.get("قيمة")) / total * 100));
        return out;
    }
    private static void treemapSplit(
            List<Map<String, Object>> group, double x, double y,
            double w, double h, Map<String, double[]> rects) {
        if (group.size() == 1) {
            rects.put(text(group.get(0).get("عنوان")),
                    new double[]{x, y, w, h});
            return;
        }
        double total = 0;
        for (Map<String, Object> r : group) total += num(r.get("قيمة"));
        double acc = 0;
        int cut = 1;
        for (int i = 0; i < group.size() - 1; i++) {
            acc += num(group.get(i).get("قيمة"));
            if (acc >= total / 2) { cut = i + 1; break; }
            cut = i + 2;
        }
        List<Map<String, Object>> first = group.subList(0, cut);
        List<Map<String, Object>> rest =
                group.subList(cut, group.size());
        double firstTotal = 0;
        for (Map<String, Object> r : first)
            firstTotal += num(r.get("قيمة"));
        double share = firstTotal / total;
        if (w >= h) {
            treemapSplit(first, x, y, w * share, h, rects);
            treemapSplit(rest, x + w * share, y, w * (1 - share), h,
                    rects);
        } else {
            treemapSplit(first, x, y, w, h * share, rects);
            treemapSplit(rest, x, y + h * share, w, h * (1 - share),
                    rects);
        }
    }
    private static List<Map<String, Object>> validateTreemap(
            Object value) {
        List<Map<String, Object>> out =
                titled(value, 2, 12, "رسم_مساحات_شجرية");
        double total = 0;
        for (Map<String, Object> r : out) total += num(r.get("قيمة"));
        List<Map<String, Object>> sorted = new ArrayList<>(out);
        sorted.sort((a, b) -> Double.compare(
                num(b.get("قيمة")), num(a.get("قيمة"))));
        Map<String, double[]> rects = new LinkedHashMap<>();
        treemapSplit(sorted, 0, 0, 100, 100, rects);
        for (Map<String, Object> r : out) {
            r.put("نسبة", round1(num(r.get("قيمة")) / total * 100));
            double[] rect = rects.get(text(r.get("عنوان")));
            r.put("س", round2(rect[0]));
            r.put("ص", round2(rect[1]));
            r.put("عرض", round2(rect[2]));
            r.put("ارتفاع", round2(rect[3]));
        }
        return out;
    }
    private static List<Map<String, Object>> validatePolar(
            Object value) {
        List<Map<String, Object>> out =
                titled(value, 3, 12, "رسم_قطبي");
        double peak = 0;
        for (Map<String, Object> r : out)
            peak = Math.max(peak, num(r.get("قيمة")));
        double step = 360.0 / out.size();
        for (int i = 0; i < out.size(); i++) {
            Map<String, Object> r = out.get(i);
            r.put("نسبة_نصف_قطر",
                    round1(num(r.get("قيمة")) / peak * 100));
            r.put("زاوية_بداية", round1(i * step));
            r.put("زاوية_نهاية", round1((i + 1) * step));
        }
        return out;
    }
    private static Map<String, Object> strongest(
            List<String> names, List<List<Object>> rows) {
        Map<String, Object> best = new LinkedHashMap<>();
        best.put("أول", names.get(0));
        best.put("ثاني", names.get(1));
        best.put("قيمة", round3(num(rows.get(0).get(1))));
        for (int i = 0; i < names.size(); i++)
            for (int j = i + 1; j < names.size(); j++)
                if (Math.abs(num(rows.get(i).get(j)))
                        > Math.abs(num(best.get("قيمة")))) {
                    best.put("أول", names.get(i));
                    best.put("ثاني", names.get(j));
                    best.put("قيمة", round3(num(rows.get(i).get(j))));
                }
        return best;
    }
    private static Map<String, Object> validateCorrelation(
            Object labelsValue, Object matrixValue) {
        List<String> names = new ArrayList<>();
        Set<String> seen = new HashSet<>();
        for (Object raw : items(labelsValue, 2, 8,
                "رسم_مصفوفة_ارتباط")) {
            String name = text(raw);
            if (name.isEmpty() || !seen.add(name))
                throw new RuntimeException(
                        "تسمية رسم_مصفوفة_ارتباط فاضية أو مكررة");
            names.add(name);
        }
        List<Object> matrix = listOf(matrixValue);
        if (matrix == null || matrix.size() != names.size())
            throw new RuntimeException(
                    "مصفوفة رسم_مصفوفة_ارتباط لازم مربعة بعدد التسميات");
        double[][] rows = new double[names.size()][names.size()];
        for (int i = 0; i < names.size(); i++) {
            List<Object> row = listOf(matrix.get(i));
            if (row == null || row.size() != names.size())
                throw new RuntimeException(
                        "كل صف في رسم_مصفوفة_ارتباط لازم بعدد التسميات");
            for (int j = 0; j < names.size(); j++)
                rows[i][j] = num(row.get(j));
        }
        for (int i = 0; i < names.size(); i++) {
            for (int j = 0; j < names.size(); j++) {
                if (rows[i][j] < -1 || rows[i][j] > 1)
                    throw new RuntimeException(
                            "قيم رسم_مصفوفة_ارتباط لازم بين -1 و1");
                if (Math.abs(rows[i][j] - rows[j][i]) > 0.001)
                    throw new RuntimeException(
                            "رسم_مصفوفة_ارتباط لازم تكون متماثلة");
            }
            if (Math.abs(rows[i][i] - 1) > 0.001)
                throw new RuntimeException(
                        "قطر رسم_مصفوفة_ارتباط لازم يكون 1");
            rows[i][i] = 1;
        }
        List<List<Object>> clean = new ArrayList<>();
        for (int i = 0; i < names.size(); i++) {
            List<Object> row = new ArrayList<>();
            for (int j = 0; j < names.size(); j++)
                row.add(round3(rows[i][j]));
            clean.add(row);
        }
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("تسميات", new ArrayList<>(names));
        List<Object> matrixOut = new ArrayList<>();
        for (List<Object> row : clean)
            matrixOut.add(new ArrayList<>(row));
        out.put("مصفوفة", matrixOut);
        out.put("أقوى_زوج", strongest(names, clean));
        return out;
    }
    public static Object sankeyFlows(Object value) {
        try { return copyMaps(validateSankey(value)); }
        catch (RuntimeException e) { return new ArrayList<>(); }
    }
    public static Object treemapAreas(Object value) {
        try { return copyMaps(validateTreemap(value)); }
        catch (RuntimeException e) { return new ArrayList<>(); }
    }
    public static Object polarSectors(Object value) {
        try { return copyMaps(validatePolar(value)); }
        catch (RuntimeException e) { return new ArrayList<>(); }
    }
    public static Object strongestCorrelation(Object labels,
                                              Object matrix) {
        try {
            return new LinkedHashMap<>((Map<String, Object>)
                    validateCorrelation(labels, matrix).get("أقوى_زوج"));
        } catch (RuntimeException e) {
            return new LinkedHashMap<>();
        }
    }
    public static Object compassDirection(Object degrees) {
        double deg = num(degrees) % 360;
        if (deg < 0) deg += 360;
        return DIRECTIONS[(int) ((deg + 22.5) / 45) % 8];
    }
    public static Object validCoordinates(Object lat, Object lng) {
        return num(lat) >= -90 && num(lat) <= 90
                && num(lng) >= -180 && num(lng) <= 180;
    }
    public static Object formatCoordinates(Object lat, Object lng) {
        if (!(Boolean) validCoordinates(lat, lng)) return "";
        return String.format(Locale.US, "%.4f, %.4f",
                num(lat), num(lng));
    }
    public static Object durationAtSpeed(Object seconds,
                                         Object speed) {
        double rate = num(speed);
        if (rate <= 0 || num(seconds) < 0) return 0L;
        return round1(num(seconds)
                / Math.max(0.25, Math.min(4, rate)));
    }
    public static Object habitStreaks(Object daysValue) {
        List<Object> raw = listOf(daysValue);
        List<Boolean> vals = new ArrayList<>();
        if (raw != null)
            for (Object v : raw)
                vals.add(v instanceof Boolean
                        ? (Boolean) v : num(v) != 0);
        Map<String, Object> out = new LinkedHashMap<>();
        if (vals.isEmpty()) {
            out.put("حالية", 0L); out.put("أطول", 0L);
            out.put("نسبة", 0L); out.put("مكتمل", 0L);
            return out;
        }
        long current = 0;
        for (int i = vals.size() - 1; i >= 0 && vals.get(i); i--)
            current++;
        long longest = 0, run = 0, done = 0;
        for (boolean v : vals) {
            run = v ? run + 1 : 0;
            longest = Math.max(longest, run);
            if (v) done++;
        }
        out.put("حالية", current);
        out.put("أطول", longest);
        out.put("نسبة", round1(done * 100.0 / vals.size()));
        out.put("مكتمل", done);
        return out;
    }
    public static Object wavePComponents() {
        return new ArrayList<>(Arrays.asList(
                "رسم_سانكي", "رسم_مساحات_شجرية", "رسم_قطبي",
                "رسم_مصفوفة_ارتباط", "منتقي_تدرج_لوني",
                "منتقي_حجم_خط_قراءة", "منتقي_تباعد_أسطر",
                "حقل_إحداثيات", "منتقي_اتجاه_بوصلة",
                "منتقي_سرعة_تشغيل", "لوحة_رسم_حر",
                "محرر_ملاحظة_منسقة", "منتقي_مقاعد",
                "جدول_حصص_أسبوعي", "قائمة_انتظار_ذكية",
                "مزاد_هادي", "لوحة_أهداف_أسبوعية",
                "متتبع_عادة_سلسلة", "مخطط_وجبات_أسبوعي",
                "بطاقة_مباراة_مباشرة"));
    }
    private static List<Map<String, Object>> validateGradients(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        Set<String> titles = new HashSet<>();
        for (Object item : items(value, 2, 8, "منتقي_تدرج_لوني")) {
            String title;
            Object colorsValue;
            Map<String, Object> map = mapOf(item);
            List<Object> pair = listOf(item);
            if (map != null) {
                title = text(getAny(map, "عنوان", "title"));
                colorsValue = getAny(map, "ألوان", "colors");
            } else if (pair != null && pair.size() >= 2) {
                title = text(pair.get(0));
                colorsValue = pair.get(1);
            } else {
                throw new RuntimeException(
                        "عنصر منتقي_تدرج_لوني لازم {عنوان، ألوان}");
            }
            if (title.isEmpty() || !titles.add(title))
                throw new RuntimeException(
                        "تدرج من غير عنوان أو عنوانه مكرر");
            List<Object> colors = new ArrayList<>();
            for (Object raw : items(colorsValue, 2, 5,
                    "ألوان التدرج")) {
                String color = normalizeHex(raw);
                if (color.isEmpty())
                    throw new RuntimeException(
                            "لون تدرج مش صالح «" + text(raw) + "»");
                colors.add(color);
            }
            Map<String, Object> row = new LinkedHashMap<>();
            row.put("عنوان", title);
            row.put("ألوان", colors);
            out.add(row);
        }
        return out;
    }
    private static int timeMinutes(Object value, String label) {
        String t = text(value).trim();
        if (!t.matches("\\d{1,2}:\\d{2}"))
            throw new RuntimeException(label + " وقت بصيغة HH:MM");
        String[] parts = t.split(":");
        int h = Integer.parseInt(parts[0]);
        int min = Integer.parseInt(parts[1]);
        if (h > 23 || min > 59)
            throw new RuntimeException(label + " وقت بصيغة HH:MM");
        return h * 60 + min;
    }
    private static Map<String, Object> scheduleEntry(Object item) {
        String day, subject, start, end, place;
        Map<String, Object> map = mapOf(item);
        List<Object> list = listOf(item);
        if (map != null) {
            day = text(getAny(map, "يوم", "day"));
            subject = text(map.containsKey("مادة") ? map.get("مادة")
                    : map.containsKey("subject") ? map.get("subject")
                    : map.get("عنوان"));
            start = text(getAny(map, "بداية", "start"));
            end = text(getAny(map, "نهاية", "end"));
            place = text(getAny(map, "مكان", "place"));
        } else if (list != null && list.size() >= 4) {
            day = text(list.get(0)); subject = text(list.get(1));
            start = text(list.get(2)); end = text(list.get(3));
            place = list.size() > 4 ? text(list.get(4)) : "";
        } else {
            throw new RuntimeException(
                    "حصة جدول_حصص_أسبوعي لازم {يوم، مادة، بداية، نهاية}");
        }
        if (!Arrays.asList(WEEKDAYS).contains(day))
            throw new RuntimeException("يوم حصة مش معروف «" + day + "»");
        if (subject.isEmpty())
            throw new RuntimeException(
                    "حصة جدول_حصص_أسبوعي من غير مادة");
        int startM = timeMinutes(start, "بداية الحصة");
        int endM = timeMinutes(end, "نهاية الحصة");
        if (endM <= startM)
            throw new RuntimeException("نهاية الحصة لازم بعد بدايتها");
        Map<String, Object> row = new LinkedHashMap<>();
        row.put("يوم", day);
        row.put("مادة", subject);
        row.put("بداية", String.format(Locale.US, "%02d:%02d",
                startM / 60, startM % 60));
        row.put("نهاية", String.format(Locale.US, "%02d:%02d",
                endM / 60, endM % 60));
        row.put("مكان", place);
        return row;
    }
    private static void sortSchedule(
            List<Map<String, Object>> entries) {
        List<String> days = Arrays.asList(WEEKDAYS);
        entries.sort(Comparator
                .comparingInt((Map<String, Object> e) ->
                        days.indexOf(text(e.get("يوم"))))
                .thenComparing(e -> text(e.get("بداية")))
                .thenComparing(e -> text(e.get("مادة"))));
    }
    private static List<Map<String, Object>> validateSchedule(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        Set<String> seen = new HashSet<>();
        for (Object item : items(value, 1, 40,
                "جدول_حصص_أسبوعي")) {
            Map<String, Object> entry = scheduleEntry(item);
            String key = entry.get("يوم") + "\u0000"
                    + entry.get("مادة") + "\u0000"
                    + entry.get("بداية");
            if (!seen.add(key))
                throw new RuntimeException(
                        "حصة جدول_حصص_أسبوعي مكررة");
            out.add(entry);
        }
        sortSchedule(out);
        return out;
    }
    private static Map<String, Object> queuePerson(Object item) {
        String name, reason;
        long priority;
        Map<String, Object> map = mapOf(item);
        List<Object> list = listOf(item);
        if (map != null) {
            name = text(map.containsKey("اسم") ? map.get("اسم")
                    : map.containsKey("name") ? map.get("name")
                    : map.get("عنوان"));
            priority = (long) num(clamp(
                    getAny(map, "أولوية", "priority") == null
                            ? 3 : getAny(map, "أولوية", "priority"),
                    1, 5));
            reason = text(getAny(map, "سبب", "reason"));
        } else if (list != null && !list.isEmpty()) {
            name = text(list.get(0));
            priority = list.size() > 1
                    ? (long) num(clamp(list.get(1), 1, 5)) : 3;
            reason = list.size() > 2 ? text(list.get(2)) : "";
        } else {
            name = text(item); priority = 3; reason = "";
        }
        if (name.isEmpty())
            throw new RuntimeException(
                    "شخص قائمة_انتظار_ذكية من غير اسم");
        Map<String, Object> row = new LinkedHashMap<>();
        row.put("اسم", name);
        row.put("أولوية", priority);
        row.put("سبب", reason);
        return row;
    }
    private static List<Map<String, Object>> validateQueue(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        Set<String> names = new HashSet<>();
        for (Object item : items(value, 1, 50,
                "قائمة_انتظار_ذكية")) {
            Map<String, Object> person = queuePerson(item);
            if (!names.add(text(person.get("اسم"))))
                throw new RuntimeException(
                        "اسم قائمة_انتظار_ذكية مكرر");
            out.add(person);
        }
        out.sort((a, b) -> Double.compare(
                num(b.get("أولوية")), num(a.get("أولوية"))));
        return out;
    }
    private static List<Map<String, Object>> validateGoals(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        Set<String> titles = new HashSet<>();
        for (Object item : items(value, 1, 12,
                "لوحة_أهداف_أسبوعية")) {
            String title, icon;
            double goal, current;
            Map<String, Object> map = mapOf(item);
            List<Object> list = listOf(item);
            if (map != null) {
                title = text(getAny(map, "عنوان", "title"));
                goal = num(getAny(map, "هدف", "goal"));
                current = num(getAny(map, "حالي", "current"));
                icon = text(getAny(map, "أيقونة", "icon"));
            } else if (list != null && list.size() >= 2) {
                title = text(list.get(0));
                goal = num(list.get(1));
                current = list.size() > 2 ? num(list.get(2)) : 0;
                icon = list.size() > 3 ? text(list.get(3)) : "star";
            } else {
                throw new RuntimeException(
                        "هدف لوحة_أهداف_أسبوعية لازم {عنوان، هدف}");
            }
            if (title.isEmpty() || !titles.add(title))
                throw new RuntimeException(
                        "هدف من غير عنوان أو عنوانه مكرر");
            if (goal <= 0)
                throw new RuntimeException(
                        "هدف لوحة_أهداف_أسبوعية لازم موجباً");
            Object clamped = clamp(current, 0, goal);
            Map<String, Object> row = new LinkedHashMap<>();
            row.put("عنوان", title);
            row.put("هدف", norm(goal));
            row.put("حالي", clamped);
            row.put("أيقونة", icon.isEmpty() ? "star" : icon);
            row.put("نسبة", round1(num(clamped) / goal * 100));
            out.add(row);
        }
        return out;
    }
    private static List<Object> validateHabitDays(Object value) {
        List<Object> out = new ArrayList<>();
        for (Object v : items(value, 7, 31, "متتبع_عادة_سلسلة"))
            out.add(v instanceof Boolean ? v : num(v) != 0);
        return out;
    }
    private static List<Map<String, Object>> validateMeals(
            Object value) {
        List<Map<String, Object>> out = new ArrayList<>();
        Set<String> days = new HashSet<>();
        for (Object item : items(value, 1, 7,
                "مخطط_وجبات_أسبوعي")) {
            String day;
            String[] meals = new String[3];
            Map<String, Object> map = mapOf(item);
            List<Object> list = listOf(item);
            if (map != null) {
                day = text(getAny(map, "يوم", "day"));
                meals[0] = text(getAny(map, "فطار", "breakfast"));
                meals[1] = text(getAny(map, "غدا", "lunch"));
                meals[2] = text(getAny(map, "عشا", "dinner"));
            } else if (list != null && !list.isEmpty()) {
                day = text(list.get(0));
                for (int i = 0; i < 3; i++)
                    meals[i] = list.size() > i + 1
                            ? text(list.get(i + 1)) : "";
            } else {
                throw new RuntimeException(
                        "يوم مخطط_وجبات_أسبوعي لازم {يوم، فطار، غدا، عشا}");
            }
            if (!Arrays.asList(WEEKDAYS).contains(day))
                throw new RuntimeException(
                        "يوم وجبات مش معروف «" + day + "»");
            if (!days.add(day))
                throw new RuntimeException(
                        "يوم مخطط_وجبات_أسبوعي مكرر");
            Map<String, Object> row = new LinkedHashMap<>();
            row.put("يوم", day);
            row.put("فطار", meals[0]);
            row.put("غدا", meals[1]);
            row.put("عشا", meals[2]);
            out.add(row);
        }
        List<String> order = Arrays.asList(WEEKDAYS);
        out.sort(Comparator.comparingInt(
                e -> order.indexOf(text(e.get("يوم")))));
        return out;
    }
    private static String seatLabel(int row, int col) {
        return String.valueOf((char) ('A' + row)) + (col + 1);
    }
    private static List<Map<String, Object>> validateStroke(
            Object value) {
        List<Map<String, Object>> points = new ArrayList<>();
        for (Object item : items(value, 2, 500, "ضربة رسم حر")) {
            double x, y;
            Map<String, Object> map = mapOf(item);
            List<Object> pair = listOf(item);
            if (map != null) {
                x = num(getAny(map, "س", "x"));
                y = num(getAny(map, "ص", "y"));
            } else if (pair != null && pair.size() >= 2) {
                x = num(pair.get(0));
                y = num(pair.get(1));
            } else {
                throw new RuntimeException("نقطة رسم حر لازم [س، ص]");
            }
            Map<String, Object> point = new LinkedHashMap<>();
            point.put("س", clamp(x, 0, 1000));
            point.put("ص", clamp(y, 0, 1000));
            points.add(point);
        }
        return points;
    }

    // ---------------- Canvas ----------------
    private static final class ChartPView extends View {
        private final Map<String, Object> m;
        private final String mode;
        private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final List<Map<String, Object>> current =
                new ArrayList<>();
        ChartPView(Context c, Map<String, Object> state, String mode) {
            super(c);
            this.m = state;
            this.mode = mode;
            setMinimumHeight(dp(c, mode.equals("رسم_حر") ? 240 : 210));
            setContentDescription(mode);
        }
        @Override protected void onMeasure(int w, int h) {
            int width = MeasureSpec.getSize(w);
            int height = dp(getContext(),
                    mode.equals("رسم_حر") ? 240 : 210);
            setMeasuredDimension(width, height);
        }
        @Override public boolean onTouchEvent(MotionEvent event) {
            if (!mode.equals("رسم_حر")) return super.onTouchEvent(event);
            getParent().requestDisallowInterceptTouchEvent(true);
            float x = Math.max(0, Math.min(getWidth(), event.getX()));
            float y = Math.max(0, Math.min(getHeight(), event.getY()));
            Map<String, Object> point = new LinkedHashMap<>();
            point.put("س", clamp(x * 1000.0 / Math.max(1, getWidth()),
                    0, 1000));
            point.put("ص", clamp(y * 1000.0 / Math.max(1, getHeight()),
                    0, 1000));
            if (event.getAction() == MotionEvent.ACTION_DOWN) {
                current.clear();
                current.add(point);
            } else if (event.getAction() == MotionEvent.ACTION_MOVE) {
                current.add(point);
                invalidate();
            } else if (event.getAction() == MotionEvent.ACTION_UP
                    || event.getAction() == MotionEvent.ACTION_CANCEL) {
                current.add(point);
                if (current.size() >= 2) {
                    @SuppressWarnings("unchecked")
                    List<List<Map<String, Object>>> strokes =
                            (List<List<Map<String, Object>>>)
                                    m.get("strokes");
                    if (strokes.size() < 200) {
                        strokes.add(new ArrayList<>(current));
                        fire(m, freehandOut(m));
                    }
                }
                current.clear();
                invalidate();
                performClick();
            }
            return true;
        }
        @Override public boolean performClick() {
            return super.performClick();
        }
        private void drawText(Canvas canvas, String s, float x, float y,
                          float size, int color, boolean bold,
                          Paint.Align align) {
            paint.setStyle(Paint.Style.FILL);
            paint.setColor(color);
            paint.setTextSize(dp(getContext(), size));
            paint.setTypeface(SahlUI.font(bold));
            paint.setTextAlign(align);
            canvas.drawText(s, x, y, paint);
        }
        @Override protected void onDraw(Canvas canvas) {
            super.onDraw(canvas);
            float w = getWidth(), h = getHeight();
            paint.setStyle(Paint.Style.FILL);
            paint.setColor(SahlUI.SURFACE_HIGH);
            canvas.drawRoundRect(new RectF(0, 0, w, h),
                    dp(getContext(), 18), dp(getContext(), 18), paint);
            if (mode.equals("سانكي")) drawSankey(canvas, w, h);
            else if (mode.equals("مساحات")) drawTreemap(canvas, w, h);
            else if (mode.equals("قطبي")) drawPolar(canvas, w, h);
            else if (mode.equals("ارتباط")) drawCorrelation(canvas, w, h);
            else if (mode.equals("بوصلة")) drawCompass(canvas, w, h);
            else if (mode.equals("رسم_حر")) drawFreehand(canvas, w, h);
        }
        private void drawSankey(Canvas canvas, float w, float h) {
            List<Map<String, Object>> links = maps(m, "value");
            List<String> sources = new ArrayList<>();
            List<String> targets = new ArrayList<>();
            Map<String, Double> sourceTotal = new LinkedHashMap<>();
            Map<String, Double> targetTotal = new LinkedHashMap<>();
            for (Map<String, Object> link : links) {
                String src = text(link.get("من"));
                String dst = text(link.get("إلى"));
                if (!sources.contains(src)) sources.add(src);
                if (!targets.contains(dst)) targets.add(dst);
                sourceTotal.put(src, sourceTotal.getOrDefault(src, 0.0)
                        + num(link.get("قيمة")));
                targetTotal.put(dst, targetTotal.getOrDefault(dst, 0.0)
                        + num(link.get("قيمة")));
            }
            double maxSide = 0;
            for (double v : sourceTotal.values()) maxSide += v;
            double targetSum = 0;
            for (double v : targetTotal.values()) targetSum += v;
            maxSide = Math.max(maxSide, targetSum);
            float top = dp(getContext(), 14);
            float usable = h - dp(getContext(), 28);
            Map<String, float[]> left = new LinkedHashMap<>();
            Map<String, float[]> right = new LinkedHashMap<>();
            float y = top;
            for (String src : sources) {
                float height = (float) (sourceTotal.get(src)
                        / maxSide * usable * 0.82);
                left.put(src, new float[]{y, Math.max(
                        dp(getContext(), 18), height), y});
                y += Math.max(dp(getContext(), 18), height)
                        + dp(getContext(), 10);
            }
            y = top;
            for (String dst : targets) {
                float height = (float) (targetTotal.get(dst)
                        / maxSide * usable * 0.82);
                right.put(dst, new float[]{y, Math.max(
                        dp(getContext(), 18), height), y});
                y += Math.max(dp(getContext(), 18), height)
                        + dp(getContext(), 10);
            }
            float leftX = w * 0.30f, rightX = w * 0.70f;
            float nodeW = dp(getContext(), 14);
            int index = 0;
            for (Map<String, Object> link : links) {
                float[] a = left.get(text(link.get("من")));
                float[] b = right.get(text(link.get("إلى")));
                float thickness = Math.max(dp(getContext(), 3),
                        (float) (num(link.get("قيمة")) / maxSide
                                * usable * 0.82));
                Path path = new Path();
                path.moveTo(leftX + nodeW, a[2]);
                path.cubicTo(w * 0.5f, a[2], w * 0.5f, b[2],
                        rightX, b[2]);
                path.lineTo(rightX, b[2] + thickness);
                path.cubicTo(w * 0.5f, b[2] + thickness,
                        w * 0.5f, a[2] + thickness,
                        leftX + nodeW, a[2] + thickness);
                path.close();
                paint.setStyle(Paint.Style.FILL);
                paint.setColor(PALETTE[index % PALETTE.length]);
                paint.setAlpha(105);
                canvas.drawPath(path, paint);
                paint.setAlpha(255);
                a[2] += thickness;
                b[2] += thickness;
                index++;
            }
            index = 0;
            for (String src : sources) {
                float[] a = left.get(src);
                paint.setColor(PALETTE[index++ % PALETTE.length]);
                canvas.drawRoundRect(new RectF(leftX, a[0],
                        leftX + nodeW, a[0] + a[1]),
                        dp(getContext(), 6), dp(getContext(), 6), paint);
                drawText(canvas, src, leftX - dp(getContext(), 8),
                        a[0] + a[1] / 2 + dp(getContext(), 4), 12,
                        SahlUI.TEXT, true, Paint.Align.RIGHT);
            }
            for (String dst : targets) {
                float[] b = right.get(dst);
                paint.setColor(PALETTE[index++ % PALETTE.length]);
                canvas.drawRoundRect(new RectF(rightX, b[0],
                        rightX + nodeW, b[0] + b[1]),
                        dp(getContext(), 6), dp(getContext(), 6), paint);
                drawText(canvas, dst, rightX + nodeW + dp(getContext(), 8),
                        b[0] + b[1] / 2 + dp(getContext(), 4), 12,
                        SahlUI.TEXT, true, Paint.Align.LEFT);
            }
        }
        private void drawTreemap(Canvas canvas, float w, float h) {
            List<Map<String, Object>> items = maps(m, "value");
            float pad = dp(getContext(), 8);
            for (int i = 0; i < items.size(); i++) {
                Map<String, Object> item = items.get(i);
                float x = pad + (float) num(item.get("س")) / 100
                        * (w - pad * 2);
                float y = pad + (float) num(item.get("ص")) / 100
                        * (h - pad * 2);
                float width = (float) num(item.get("عرض")) / 100
                        * (w - pad * 2);
                float height = (float) num(item.get("ارتفاع")) / 100
                        * (h - pad * 2);
                paint.setStyle(Paint.Style.FILL);
                paint.setColor(PALETTE[i % PALETTE.length]);
                canvas.drawRoundRect(new RectF(x + 2, y + 2,
                        x + width - 2, y + height - 2),
                        dp(getContext(), 10), dp(getContext(), 10),
                        paint);
                if (width > dp(getContext(), 54)
                        && height > dp(getContext(), 34)) {
                    drawText(canvas, text(item.get("عنوان")),
                            x + width / 2, y + height / 2, 12,
                            Color.WHITE, true, Paint.Align.CENTER);
                    drawText(canvas, text(item.get("نسبة")) + "%",
                            x + width / 2,
                            y + height / 2 + dp(getContext(), 16), 11,
                            Color.WHITE, false, Paint.Align.CENTER);
                }
            }
        }
        private void drawPolar(Canvas canvas, float w, float h) {
            List<Map<String, Object>> items = maps(m, "value");
            float cx = w / 2, cy = h / 2;
            float maxR = Math.min(w, h) * 0.40f;
            paint.setStyle(Paint.Style.STROKE);
            paint.setStrokeWidth(dp(getContext(), 1));
            paint.setColor(SahlUI.OUTLINE);
            for (int ring = 1; ring <= 4; ring++)
                canvas.drawCircle(cx, cy, maxR * ring / 4, paint);
            for (int i = 0; i < items.size(); i++) {
                Map<String, Object> item = items.get(i);
                float r = maxR * (float) num(
                        item.get("نسبة_نصف_قطر")) / 100;
                float start = (float) num(item.get("زاوية_بداية")) - 90;
                float sweep = (float) (num(item.get("زاوية_نهاية"))
                        - num(item.get("زاوية_بداية")));
                paint.setStyle(Paint.Style.FILL);
                paint.setColor(PALETTE[i % PALETTE.length]);
                paint.setAlpha(205);
                canvas.drawArc(new RectF(cx - r, cy - r, cx + r, cy + r),
                        start, sweep, true, paint);
                paint.setAlpha(255);
                double mid = Math.toRadians(start + sweep / 2);
                float lx = cx + (float) Math.cos(mid) * (maxR + dp(
                        getContext(), 14));
                float ly = cy + (float) Math.sin(mid) * (maxR + dp(
                        getContext(), 14));
                drawText(canvas, text(item.get("عنوان")), lx, ly, 11,
                        SahlUI.TEXT, true, Paint.Align.CENTER);
            }
        }
        private void drawCorrelation(Canvas canvas, float w, float h) {
            Map<String, Object> value =
                    (Map<String, Object>) m.get("value");
            List<Object> labels = listOf(value.get("تسميات"));
            List<Object> matrix = listOf(value.get("مصفوفة"));
            int n = labels.size();
            float labelW = dp(getContext(), 54);
            float top = dp(getContext(), 28);
            float cell = Math.min((w - labelW - dp(getContext(), 10)) / n,
                    (h - top - dp(getContext(), 8)) / n);
            for (int j = 0; j < n; j++)
                drawText(canvas, text(labels.get(j)),
                        labelW + cell * j + cell / 2,
                        dp(getContext(), 18), 11, SahlUI.TEXT, true,
                        Paint.Align.CENTER);
            for (int i = 0; i < n; i++) {
                drawText(canvas, text(labels.get(i)),
                        labelW - dp(getContext(), 6),
                        top + cell * i + cell / 2 + dp(getContext(), 4),
                        11, SahlUI.TEXT, true, Paint.Align.RIGHT);
                List<Object> row = listOf(matrix.get(i));
                for (int j = 0; j < n; j++) {
                    double v = num(row.get(j));
                    int base = v >= 0 ? 0xFF256B57 : 0xFFB08968;
                    paint.setStyle(Paint.Style.FILL);
                    paint.setColor(base);
                    paint.setAlpha(35 + (int) (Math.abs(v) * 220));
                    float x = labelW + cell * j;
                    float y = top + cell * i;
                    canvas.drawRoundRect(new RectF(x + 2, y + 2,
                            x + cell - 2, y + cell - 2),
                            dp(getContext(), 8), dp(getContext(), 8),
                            paint);
                    paint.setAlpha(255);
                    if (cell > dp(getContext(), 34))
                        drawText(canvas, text(round2(v)), x + cell / 2,
                                y + cell / 2 + dp(getContext(), 4), 11,
                                Math.abs(v) > 0.55
                                        ? Color.WHITE : SahlUI.TEXT,
                                true, Paint.Align.CENTER);
                }
            }
        }
        private void drawCompass(Canvas canvas, float w, float h) {
            float cx = w / 2, cy = h / 2;
            float r = Math.min(w, h) * 0.38f;
            paint.setStyle(Paint.Style.FILL);
            paint.setColor(SahlUI.SURFACE);
            canvas.drawCircle(cx, cy, r, paint);
            paint.setStyle(Paint.Style.STROKE);
            paint.setStrokeWidth(dp(getContext(), 2));
            paint.setColor(SahlUI.ACCENT);
            canvas.drawCircle(cx, cy, r, paint);
            String[] marks = {"ش", "ش ق", "ق", "ج ق",
                    "ج", "ج غ", "غ", "ش غ"};
            for (int i = 0; i < 8; i++) {
                double angle = Math.toRadians(i * 45 - 90);
                float x = cx + (float) Math.cos(angle)
                        * (r - dp(getContext(), 18));
                float y = cy + (float) Math.sin(angle)
                        * (r - dp(getContext(), 18));
                drawText(canvas, marks[i], x, y + dp(getContext(), 4), 12,
                        i == 0 ? SahlUI.ACCENT : SahlUI.TEXT_DIM,
                        i == 0, Paint.Align.CENTER);
            }
            double degrees = num(m.get("value"));
            double angle = Math.toRadians(degrees - 90);
            float nx = cx + (float) Math.cos(angle) * (r * 0.68f);
            float ny = cy + (float) Math.sin(angle) * (r * 0.68f);
            paint.setStrokeWidth(dp(getContext(), 4));
            paint.setStrokeCap(Paint.Cap.ROUND);
            paint.setColor(SahlUI.ACCENT);
            canvas.drawLine(cx, cy, nx, ny, paint);
            paint.setStyle(Paint.Style.FILL);
            canvas.drawCircle(cx, cy, dp(getContext(), 6), paint);
            drawText(canvas, text(norm(degrees)) + "°", cx,
                    cy + r + dp(getContext(), 20), 13, SahlUI.TEXT,
                    true, Paint.Align.CENTER);
        }
        private void drawStroke(Canvas canvas,
                                List<Map<String, Object>> stroke,
                                float w, float h, int color) {
            if (stroke.size() < 2) return;
            Path path = new Path();
            for (int i = 0; i < stroke.size(); i++) {
                float x = (float) num(stroke.get(i).get("س")) / 1000 * w;
                float y = (float) num(stroke.get(i).get("ص")) / 1000 * h;
                if (i == 0) path.moveTo(x, y);
                else path.lineTo(x, y);
            }
            paint.setStyle(Paint.Style.STROKE);
            paint.setStrokeWidth(dp(getContext(), 3));
            paint.setStrokeCap(Paint.Cap.ROUND);
            paint.setStrokeJoin(Paint.Join.ROUND);
            paint.setColor(color);
            canvas.drawPath(path, paint);
        }
        private void drawFreehand(Canvas canvas, float w, float h) {
            @SuppressWarnings("unchecked")
            List<List<Map<String, Object>>> strokes =
                    (List<List<Map<String, Object>>>) m.get("strokes");
            int color = Color.parseColor(text(m.get("color")));
            if (strokes.isEmpty() && current.isEmpty())
                drawText(canvas, "ارسم هنا بإصبعك", w / 2, h / 2, 14,
                        SahlUI.TEXT_DIM, false, Paint.Align.CENTER);
            for (List<Map<String, Object>> stroke : strokes)
                drawStroke(canvas, stroke, w, h, color);
            drawStroke(canvas, current, w, h, color);
        }
    }
    private static LinearLayout chartShell(
            ViewGroup parent, Map<String, Object> m, String mode,
            String iconName, String title, Builder extra) {
        LinearLayout box = card(parent, false);
        box.setTag(m);
        head(box, iconName, title);
        ChartPView view = new ChartPView(parent.getContext(), m, mode);
        box.addView(view, SahlUI.lp(box, 8));
        m.put("__chart", view);
        if (extra != null) {
            LinearLayout dyn = new LinearLayout(parent.getContext());
            dyn.setOrientation(LinearLayout.VERTICAL);
            box.addView(dyn, SahlUI.lp(box, 4));
            m.put("__dyn", dyn);
            m.put("__builder", extra);
            extra.build(dyn);
        }
        return box;
    }

    // ---------------- رسوم ----------------
    private interface ValidatorP {
        List<Map<String, Object>> validate(Object v);
    }
    private static Object titledChart(ViewGroup parent, Object[] args,
                                      String kind, String mode,
                                      String title,
                                      ValidatorP validator) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, kind);
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("__uiP", kind);
        m.put("value", validator.validate(a[0]));
        m.put("__cb", cb[0]);
        return chartShell(parent, m, mode, "apps", title, dyn -> {
            List<Map<String, Object>> rows = maps(m, "value");
            StringBuilder summary = new StringBuilder();
            for (Map<String, Object> r : rows) {
                if (summary.length() > 0) summary.append(" · ");
                if (r.containsKey("من"))
                    summary.append(r.get("من")).append(" ← ")
                            .append(r.get("إلى")).append(" ")
                            .append(r.get("نسبة")).append("%");
                else
                    summary.append(r.get("عنوان")).append(" ")
                            .append(r.containsKey("نسبة")
                                    ? r.get("نسبة") + "%"
                                    : r.get("نسبة_نصف_قطر") + "%");
            }
            note(dyn, summary.toString());
        });
    }
    public static Object sankeyChart(ViewGroup parent,
                                     Object... args) {
        return titledChart(parent, args, "رسم_سانكي", "سانكي",
                "رسم سانكي للتدفق", SahlWaveP::validateSankey);
    }
    public static Object treemapChart(ViewGroup parent,
                                      Object... args) {
        return titledChart(parent, args, "رسم_مساحات_شجرية",
                "مساحات", "رسم مساحات شجرية",
                SahlWaveP::validateTreemap);
    }
    public static Object polarChart(ViewGroup parent,
                                    Object... args) {
        return titledChart(parent, args, "رسم_قطبي", "قطبي",
                "رسم قطبي", SahlWaveP::validatePolar);
    }
    private static Object chartValue(Object view, String kind,
                                     String name) {
        return copyMaps(maps(handle(view, kind, name), "value"));
    }
    private static Object chartUpdate(Object view, Object value,
                                      String kind, String name,
                                      ValidatorP validator) {
        Map<String, Object> m = handle(view, kind, name);
        List<Map<String, Object>> next = validator.validate(value);
        if (!next.equals(m.get("value"))) {
            m.put("value", next);
            redraw(m);
            fire(m, copyMaps(next));
        }
        return copyMaps(maps(m, "value"));
    }
    private static Map<String, Object> peakRow(
            Object view, String kind, String name) {
        Map<String, Object> best = null;
        for (Map<String, Object> r : maps(handle(view, kind, name),
                "value"))
            if (best == null
                    || num(r.get("قيمة")) > num(best.get("قيمة")))
                best = r;
        Map<String, Object> out = new LinkedHashMap<>();
        for (Map.Entry<String, Object> e : best.entrySet())
            out.put(e.getKey(), e.getValue() instanceof List
                    ? new ArrayList<>((List<?>) e.getValue())
                    : e.getValue());
        return out;
    }
    public static Object sankeyValue(Object view) {
        return chartValue(view, "رسم_سانكي", "قيمة_سانكي");
    }
    public static Object updateSankey(Object view, Object value) {
        return chartUpdate(view, value, "رسم_سانكي", "حدث_سانكي",
                SahlWaveP::validateSankey);
    }
    public static Object sankeyTotal(Object view) {
        double total = 0;
        for (Map<String, Object> r : maps(
                handle(view, "رسم_سانكي", "مجموع_تدفق_سانكي"),
                "value"))
            total += num(r.get("قيمة"));
        return norm(total);
    }
    public static Object sankeyStrongest(Object view) {
        return peakRow(view, "رسم_سانكي", "أقوى_تدفق_سانكي");
    }
    public static Object treemapValue(Object view) {
        return chartValue(view, "رسم_مساحات_شجرية",
                "قيمة_مساحات_شجرية");
    }
    public static Object updateTreemap(Object view, Object value) {
        return chartUpdate(view, value, "رسم_مساحات_شجرية",
                "حدث_مساحات_شجرية", SahlWaveP::validateTreemap);
    }
    public static Object treemapLargest(Object view) {
        return peakRow(view, "رسم_مساحات_شجرية",
                "أكبر_مساحة_شجرية");
    }
    public static Object polarValue(Object view) {
        return chartValue(view, "رسم_قطبي", "قيمة_قطبي");
    }
    public static Object updatePolar(Object view, Object value) {
        return chartUpdate(view, value, "رسم_قطبي", "حدث_قطبي",
                SahlWaveP::validatePolar);
    }
    public static Object polarPeak(Object view) {
        return peakRow(view, "رسم_قطبي", "أعلى_قطاع_قطبي");
    }
    @SuppressWarnings("unchecked")
    private static Map<String, Object> correlationOut(
            Map<String, Object> m) {
        Map<String, Object> value =
                (Map<String, Object>) m.get("value");
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("تسميات",
                new ArrayList<>((List<Object>) value.get("تسميات")));
        List<Object> matrix = new ArrayList<>();
        for (Object row : (List<Object>) value.get("مصفوفة"))
            matrix.add(new ArrayList<>((List<Object>) row));
        out.put("مصفوفة", matrix);
        out.put("أقوى_زوج", new LinkedHashMap<>(
                (Map<String, Object>) value.get("أقوى_زوج")));
        return out;
    }
    public static Object correlationMatrix(ViewGroup parent,
                                           Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 2, 2, "رسم_مصفوفة_ارتباط");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("__uiP", "رسم_مصفوفة_ارتباط");
        m.put("value", validateCorrelation(a[0], a[1]));
        m.put("__cb", cb[0]);
        return chartShell(parent, m, "ارتباط", "apps",
                "مصفوفة ارتباط", dyn -> {
                    Map<String, Object> best = (Map<String, Object>)
                            ((Map<String, Object>) m.get("value"))
                                    .get("أقوى_زوج");
                    note(dyn, "أقوى ارتباط: " + best.get("أول")
                            + " × " + best.get("ثاني") + " = "
                            + best.get("قيمة"));
                });
    }
    public static Object correlationValue(Object view) {
        return correlationOut(handle(view, "رسم_مصفوفة_ارتباط",
                "قيمة_ارتباط"));
    }
    public static Object updateCorrelation(Object view, Object labels,
                                           Object matrix) {
        Map<String, Object> m = handle(view, "رسم_مصفوفة_ارتباط",
                "حدث_ارتباط");
        Map<String, Object> next = validateCorrelation(labels, matrix);
        if (!next.equals(m.get("value"))) {
            m.put("value", next);
            redraw(m);
            fire(m, correlationOut(m));
        }
        return correlationOut(m);
    }
    @SuppressWarnings("unchecked")
    public static Object correlationPair(Object view, Object first,
                                         Object second) {
        Map<String, Object> value = (Map<String, Object>) handle(
                view, "رسم_مصفوفة_ارتباط", "قيمة_ارتباط_زوج")
                .get("value");
        List<String> labels = new ArrayList<>();
        for (Object label : (List<Object>) value.get("تسميات"))
            labels.add(text(label));
        int i = indexOf(labels, first, "متغير ارتباط");
        int j = indexOf(labels, second, "متغير ارتباط");
        return ((List<Object>) ((List<Object>) value.get("مصفوفة"))
                .get(i)).get(j);
    }
    @SuppressWarnings("unchecked")
    public static Object correlationStrongest(Object view) {
        Map<String, Object> value = (Map<String, Object>) handle(
                view, "رسم_مصفوفة_ارتباط", "أقوى_ارتباط").get("value");
        return new LinkedHashMap<>(
                (Map<String, Object>) value.get("أقوى_زوج"));
    }

    // ---------------- منتقيات قراءة وتصميم ----------------
    private static Map<String, Object> gradientOut(
            Map<String, Object> m) {
        Map<String, Object> item = maps(m, "presets")
                .get((int) num(m.get("index")));
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", item.get("عنوان"));
        out.put("ألوان",
                new ArrayList<>((List<Object>) item.get("ألوان")));
        return out;
    }
    public static Object gradientPicker(ViewGroup parent,
                                        Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "منتقي_تدرج_لوني");
        List<Map<String, Object>> presets = validateGradients(a[0]);
        int index = a.length > 1
                ? indexOf(titlesOf(presets, "عنوان"), a[1], "تدرج") : 0;
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("__uiP", "منتقي_تدرج_لوني");
        m.put("presets", presets);
        m.put("index", (long) index);
        m.put("__cb", cb[0]);
        return shell(parent, m, "palette", "منتقي تدرج لوني", true,
                dyn -> {
                    Context c = dyn.getContext();
                    Map<String, Object> current = gradientOut(m);
                    List<Object> colors =
                            (List<Object>) current.get("ألوان");
                    int[] parsed = new int[colors.size()];
                    for (int i = 0; i < colors.size(); i++)
                        parsed[i] = Color.parseColor(text(colors.get(i)));
                    View preview = new View(c);
                    GradientDrawable gradient = new GradientDrawable(
                            GradientDrawable.Orientation.LEFT_RIGHT,
                            parsed);
                    gradient.setCornerRadius(dp(c, 18));
                    preview.setBackground(gradient);
                    preview.setContentDescription(
                            "معاينة تدرج " + current.get("عنوان"));
                    dyn.addView(preview, new LinearLayout.LayoutParams(
                            ViewGroup.LayoutParams.MATCH_PARENT,
                            dp(c, 72)));
                    note(dyn, text(current.get("عنوان")) + " · "
                            + colors);
                    List<String> titles =
                            titlesOf(maps(m, "presets"), "عنوان");
                    chips(dyn, titles,
                            new HashSet<>(Arrays.asList(
                                    text(current.get("عنوان")))), 3,
                            i -> setGradientIndex(m, i));
                });
    }
    private static Object setGradientIndex(Map<String, Object> m,
                                           int index) {
        if ((int) num(m.get("index")) != index) {
            m.put("index", (long) index);
            redraw(m);
            fire(m, gradientOut(m));
        }
        return gradientOut(m);
    }
    public static Object gradientValue(Object view) {
        return gradientOut(handle(view, "منتقي_تدرج_لوني",
                "قيمة_تدرج_لوني"));
    }
    public static Object setGradient(Object view, Object value) {
        Map<String, Object> m = handle(view, "منتقي_تدرج_لوني",
                "عين_تدرج_لوني");
        return setGradientIndex(m, indexOf(
                titlesOf(maps(m, "presets"), "عنوان"), value, "تدرج"));
    }
    public static Object gradientColors(Object view) {
        return gradientOut(handle(view, "منتقي_تدرج_لوني",
                "ألوان_تدرج_لوني")).get("ألوان");
    }
    private static Object setScalar(Map<String, Object> m,
                                    Object value) {
        if (!value.equals(m.get("value"))) {
            m.put("value", value);
            redraw(m);
            fire(m, value);
        }
        return m.get("value");
    }
    public static Object readingFontPicker(ViewGroup parent,
                                           Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "منتقي_حجم_خط_قراءة");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("__uiP", "منتقي_حجم_خط_قراءة");
        m.put("title", text(a[0]));
        m.put("value", a.length > 1
                ? (long) num(clamp(a[1], 12, 28)) : 16L);
        m.put("__cb", cb[0]);
        return shell(parent, m, "edit", text(a[0]), false, dyn -> {
            Context c = dyn.getContext();
            TextView preview = label(c,
                    "نص تجريبي للقراءة الهادية على الهاتف",
                    (float) num(m.get("value")), SahlUI.TEXT, false);
            preview.setPadding(dp(c, 12), dp(c, 12), dp(c, 12),
                    dp(c, 12));
            preview.setBackground(bg(c, SahlUI.SURFACE_HIGH, 16));
            dyn.addView(preview, SahlUI.lp(dyn, 6));
            LinearLayout controls = row(c);
            TextView minus = pill(c, "أصغر", false);
            minus.setOnClickListener(v -> growReadingFontState(m, -1));
            TextView value = label(c, text(m.get("value")) + "pt",
                    15f, SahlUI.TEXT, true);
            value.setGravity(Gravity.CENTER);
            TextView plus = pill(c, "أكبر", true);
            plus.setOnClickListener(v -> growReadingFontState(m, 1));
            controls.addView(minus, weight());
            controls.addView(value, weight());
            controls.addView(plus, weight());
            dyn.addView(controls, SahlUI.lp(dyn, 6));
        });
    }
    private static Object growReadingFontState(
            Map<String, Object> m, long delta) {
        return setScalar(m, (long) num(clamp(
                num(m.get("value")) + delta, 12, 28)));
    }
    public static Object readingFontValue(Object view) {
        return handle(view, "منتقي_حجم_خط_قراءة",
                "قيمة_حجم_خط_قراءة").get("value");
    }
    public static Object setReadingFont(Object view, Object value) {
        return setScalar(handle(view, "منتقي_حجم_خط_قراءة",
                "عين_حجم_خط_قراءة"),
                (long) num(clamp(value, 12, 28)));
    }
    public static Object growReadingFont(Object view,
                                         Object... rest) {
        long delta = rest.length > 0 ? (long) num(rest[0]) : 1;
        return growReadingFontState(handle(view,
                "منتقي_حجم_خط_قراءة", "كبر_خط_قراءة"), delta);
    }
    public static Object readingFontScale(Object view) {
        return round(num(handle(view, "منتقي_حجم_خط_قراءة",
                "مقياس_خط_قراءة").get("value")) / 16, 3);
    }
    private static String spacingLabel(double value) {
        if (value <= 1.05) return "مضغوط";
        if (value <= 1.35) return "مريح";
        if (value <= 1.6) return "واسع";
        return "واسع جداً";
    }
    public static Object lineSpacingPicker(ViewGroup parent,
                                           Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "منتقي_تباعد_أسطر");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("__uiP", "منتقي_تباعد_أسطر");
        m.put("title", text(a[0]));
        m.put("value", norm(a.length > 1
                ? snap(num(a[1]), SPACINGS) : 1.3));
        m.put("__cb", cb[0]);
        return shell(parent, m, "edit", text(a[0]), false, dyn -> {
            Context c = dyn.getContext();
            TextView preview = label(c,
                    "سطر أول للقراءة\nسطر ثانٍ يوضح التباعد\nسطر ثالث هادي",
                    15f, SahlUI.TEXT, false);
            preview.setLineSpacing(0, (float) num(m.get("value")));
            preview.setPadding(dp(c, 12), dp(c, 10), dp(c, 12),
                    dp(c, 10));
            preview.setBackground(bg(c, SahlUI.SURFACE_HIGH, 16));
            dyn.addView(preview, SahlUI.lp(dyn, 6));
            List<String> titles = new ArrayList<>();
            for (double spacing : SPACINGS)
                titles.add(text(norm(spacing)));
            chips(dyn, titles, new HashSet<>(Arrays.asList(
                    text(m.get("value")))), 5,
                    i -> setScalar(m, norm(SPACINGS[i])));
            note(dyn, spacingLabel(num(m.get("value"))));
        });
    }
    public static Object lineSpacingValue(Object view) {
        return handle(view, "منتقي_تباعد_أسطر",
                "قيمة_تباعد_أسطر").get("value");
    }
    public static Object setLineSpacing(Object view, Object value) {
        return setScalar(handle(view, "منتقي_تباعد_أسطر",
                "عين_تباعد_أسطر"), norm(snap(num(value), SPACINGS)));
    }
    public static Object lineSpacingLabel(Object view) {
        return spacingLabel(num(handle(view, "منتقي_تباعد_أسطر",
                "وصف_تباعد_أسطر").get("value")));
    }
    private static Map<String, Object> coordinatesOut(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("خط_عرض", m.get("lat"));
        out.put("خط_طول", m.get("lng"));
        out.put("نص", formatCoordinates(m.get("lat"), m.get("lng")));
        return out;
    }
    private static double[] parseCoordinates(Object latRaw,
                                             Object lngRaw) {
        double lat = num(latRaw), lng = num(lngRaw);
        if (!(Boolean) validCoordinates(lat, lng))
            throw new RuntimeException(
                    "حقل_إحداثيات خارج نطاق خط العرض/الطول");
        return new double[]{num(round(lat, 6)), num(round(lng, 6))};
    }
    private static Object setCoordinatesState(
            Map<String, Object> m, Object latRaw, Object lngRaw) {
        double[] parsed = parseCoordinates(latRaw, lngRaw);
        Object lat = norm(parsed[0]), lng = norm(parsed[1]);
        if (!lat.equals(m.get("lat")) || !lng.equals(m.get("lng"))) {
            m.put("lat", lat);
            m.put("lng", lng);
            redraw(m);
            fire(m, coordinatesOut(m));
        }
        return coordinatesOut(m);
    }
    public static Object coordinateInput(ViewGroup parent,
                                         Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 3, "حقل_إحداثيات");
        double[] parsed = parseCoordinates(
                a.length > 1 ? a[1] : 30.0444,
                a.length > 2 ? a[2] : 31.2357);
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("__uiP", "حقل_إحداثيات");
        m.put("title", text(a[0]));
        m.put("lat", norm(parsed[0]));
        m.put("lng", norm(parsed[1]));
        m.put("__cb", cb[0]);
        return shell(parent, m, "location_on", text(a[0]), false,
                dyn -> {
                    Context c = dyn.getContext();
                    LinearLayout fields = row(c);
                    EditText lat = coordinateField(c, "خط العرض",
                            text(m.get("lat")));
                    EditText lng = coordinateField(c, "خط الطول",
                            text(m.get("lng")));
                    LinearLayout.LayoutParams lp1 = weight();
                    lp1.setMarginEnd(dp(c, 8));
                    fields.addView(lat, lp1);
                    fields.addView(lng, weight());
                    dyn.addView(fields, SahlUI.lp(dyn, 6));
                    TextView error = label(c, "", 12.5f,
                            0xFF9C3D2E, false);
                    TextView apply = pill(c, "تطبيق الإحداثيات", true);
                    apply.setOnClickListener(v -> {
                        try {
                            setCoordinatesState(m,
                                    lat.getText().toString(),
                                    lng.getText().toString());
                        } catch (RuntimeException e) {
                            error.setText(e.getMessage());
                        }
                    });
                    dyn.addView(apply, SahlUI.lp(dyn, 6));
                    dyn.addView(error, SahlUI.lp(dyn, 2));
                    note(dyn, text(coordinatesOut(m).get("نص")));
                });
    }
    private static EditText coordinateField(Context c, String hint,
                                            String value) {
        EditText field = new EditText(c);
        field.setHint(hint);
        field.setText(value);
        field.setSingleLine(true);
        field.setInputType(InputType.TYPE_CLASS_NUMBER
                | InputType.TYPE_NUMBER_FLAG_DECIMAL
                | InputType.TYPE_NUMBER_FLAG_SIGNED);
        field.setTextColor(SahlUI.TEXT);
        field.setHintTextColor(SahlUI.TEXT_DIM);
        field.setTypeface(SahlUI.font(false));
        field.setPadding(dp(c, 12), dp(c, 10), dp(c, 12), dp(c, 10));
        field.setBackground(bg(c, SahlUI.SURFACE_HIGH, 16));
        field.setMinHeight(dp(c, 52));
        field.setContentDescription(hint);
        return field;
    }
    public static Object coordinatesValue(Object view) {
        return coordinatesOut(handle(view, "حقل_إحداثيات",
                "قيمة_إحداثيات"));
    }
    public static Object setCoordinates(Object view, Object lat,
                                        Object lng) {
        return setCoordinatesState(handle(view, "حقل_إحداثيات",
                "عين_إحداثيات"), lat, lng);
    }
    public static Object coordinatesText(Object view) {
        return coordinatesOut(handle(view, "حقل_إحداثيات",
                "نص_إحداثيات")).get("نص");
    }
    private static Map<String, Object> compassOut(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("درجات", m.get("value"));
        out.put("اتجاه", compassDirection(m.get("value")));
        return out;
    }
    private static Object normalizeDegrees(Object value) {
        double degrees = num(value) % 360;
        if (degrees < 0) degrees += 360;
        return round1(degrees);
    }
    private static Object setCompassState(Map<String, Object> m,
                                          Object value) {
        Object degrees = normalizeDegrees(value);
        if (!degrees.equals(m.get("value"))) {
            m.put("value", degrees);
            redraw(m);
            fire(m, compassOut(m));
        }
        return compassOut(m);
    }
    public static Object compassPicker(ViewGroup parent,
                                       Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "منتقي_اتجاه_بوصلة");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("__uiP", "منتقي_اتجاه_بوصلة");
        m.put("title", text(a[0]));
        m.put("value", a.length > 1 ? normalizeDegrees(a[1]) : 0L);
        m.put("__cb", cb[0]);
        return chartShell(parent, m, "بوصلة", "map", text(a[0]),
                dyn -> {
                    Context c = dyn.getContext();
                    note(dyn, text(compassOut(m).get("اتجاه"))
                            + " · " + m.get("value") + "°");
                    LinearLayout controls = row(c);
                    TextView left = pill(c, "لف شمالاً 15°", false);
                    left.setOnClickListener(v -> setCompassState(m,
                            num(m.get("value")) - 15));
                    TextView right = pill(c, "لف يميناً 15°", true);
                    right.setOnClickListener(v -> setCompassState(m,
                            num(m.get("value")) + 15));
                    LinearLayout.LayoutParams lp = weight();
                    lp.setMarginEnd(dp(c, 8));
                    controls.addView(left, lp);
                    controls.addView(right, weight());
                    dyn.addView(controls, SahlUI.lp(dyn, 6));
                });
    }
    public static Object compassValue(Object view) {
        return compassOut(handle(view, "منتقي_اتجاه_بوصلة",
                "قيمة_اتجاه_بوصلة"));
    }
    public static Object setCompass(Object view, Object value) {
        return setCompassState(handle(view, "منتقي_اتجاه_بوصلة",
                "عين_اتجاه_بوصلة"), value);
    }
    public static Object rotateCompass(Object view, Object delta) {
        Map<String, Object> m = handle(view, "منتقي_اتجاه_بوصلة",
                "ادر_بوصلة");
        return setCompassState(m, num(m.get("value")) + num(delta));
    }
    private static String speedText(Object value) {
        return text(norm(num(value))) + "×";
    }
    public static Object playbackSpeedPicker(ViewGroup parent,
                                             Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "منتقي_سرعة_تشغيل");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("__uiP", "منتقي_سرعة_تشغيل");
        m.put("title", text(a[0]));
        m.put("value", norm(a.length > 1
                ? snap(num(a[1]), SPEEDS) : 1));
        m.put("__cb", cb[0]);
        return shell(parent, m, "play_arrow", text(a[0]), true, dyn -> {
            List<String> titles = new ArrayList<>();
            for (double speed : SPEEDS) titles.add(speedText(speed));
            chips(dyn, titles, new HashSet<>(Arrays.asList(
                    speedText(m.get("value")))), 3,
                    i -> setScalar(m, norm(SPEEDS[i])));
            note(dyn, "درس 10 دقائق يخلص في "
                    + durationAtSpeed(600, m.get("value")) + " ثانية");
        });
    }
    public static Object playbackSpeedValue(Object view) {
        return handle(view, "منتقي_سرعة_تشغيل",
                "قيمة_سرعة_تشغيل").get("value");
    }
    public static Object setPlaybackSpeed(Object view, Object value) {
        return setScalar(handle(view, "منتقي_سرعة_تشغيل",
                "عين_سرعة_تشغيل"), norm(snap(num(value), SPEEDS)));
    }
    public static Object playbackSpeedText(Object view) {
        return speedText(handle(view, "منتقي_سرعة_تشغيل",
                "نص_سرعة_تشغيل").get("value"));
    }

    // ---------------- رسم حر وملاحظة ومقاعد ----------------
    @SuppressWarnings("unchecked")
    private static Map<String, Object> freehandOut(
            Map<String, Object> m) {
        List<List<Map<String, Object>>> strokes =
                (List<List<Map<String, Object>>>) m.get("strokes");
        long points = 0;
        for (List<Map<String, Object>> stroke : strokes)
            points += stroke.size();
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", m.get("title"));
        out.put("لون", m.get("color"));
        out.put("ضربات", (long) strokes.size());
        out.put("نقاط", points);
        return out;
    }
    public static Object freehandCanvas(ViewGroup parent,
                                        Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "لوحة_رسم_حر");
        String color = a.length > 1 ? normalizeHex(a[1]) : "#256B57";
        if (color.isEmpty())
            throw new RuntimeException(
                    "لوحة_رسم_حر لون مش صالح «" + text(a[1]) + "»");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("__uiP", "لوحة_رسم_حر");
        m.put("title", text(a[0]));
        m.put("color", color);
        m.put("strokes", new ArrayList<>());
        m.put("__cb", cb[0]);
        return chartShell(parent, m, "رسم_حر", "edit", text(a[0]),
                dyn -> {
                    Context c = dyn.getContext();
                    Map<String, Object> value = freehandOut(m);
                    note(dyn, value.get("ضربات") + " ضربة · "
                            + value.get("نقاط") + " نقطة");
                    LinearLayout controls = row(c);
                    TextView undo = pill(c, "تراجع", false);
                    undo.setOnClickListener(v -> undoFreehandState(m));
                    TextView clear = pill(c, "مسح اللوحة", false);
                    clear.setOnClickListener(v -> clearFreehandState(m));
                    LinearLayout.LayoutParams lp = weight();
                    lp.setMarginEnd(dp(c, 8));
                    controls.addView(undo, lp);
                    controls.addView(clear, weight());
                    dyn.addView(controls, SahlUI.lp(dyn, 6));
                });
    }
    public static Object freehandValue(Object view) {
        return freehandOut(handle(view, "لوحة_رسم_حر",
                "قيمة_رسم_حر"));
    }
    @SuppressWarnings("unchecked")
    public static Object addFreehandStroke(Object view, Object value) {
        Map<String, Object> m = handle(view, "لوحة_رسم_حر",
                "ضف_ضربة_رسم");
        List<List<Map<String, Object>>> strokes =
                (List<List<Map<String, Object>>>) m.get("strokes");
        if (strokes.size() >= 200)
            throw new RuntimeException("لوحة_رسم_حر وصلت 200 ضربة");
        strokes.add(validateStroke(value));
        redraw(m);
        fire(m, freehandOut(m));
        return freehandOut(m);
    }
    @SuppressWarnings("unchecked")
    private static Object undoFreehandState(Map<String, Object> m) {
        List<List<Map<String, Object>>> strokes =
                (List<List<Map<String, Object>>>) m.get("strokes");
        if (!strokes.isEmpty()) {
            strokes.remove(strokes.size() - 1);
            redraw(m);
            fire(m, freehandOut(m));
        }
        return freehandOut(m);
    }
    public static Object undoFreehand(Object view) {
        return undoFreehandState(handle(view, "لوحة_رسم_حر",
                "تراجع_رسم_حر"));
    }
    @SuppressWarnings("unchecked")
    private static Object clearFreehandState(Map<String, Object> m) {
        List<List<Map<String, Object>>> strokes =
                (List<List<Map<String, Object>>>) m.get("strokes");
        if (!strokes.isEmpty()) {
            strokes.clear();
            redraw(m);
            fire(m, freehandOut(m));
        }
        return freehandOut(m);
    }
    public static Object clearFreehand(Object view) {
        return clearFreehandState(handle(view, "لوحة_رسم_حر",
                "امسح_رسم_حر"));
    }
    private static Map<String, Object> noteOut(
            Map<String, Object> m) {
        String noteText = text(m.get("text"));
        long words = noteText.trim().isEmpty() ? 0
                : noteText.trim().split("\\s+").length;
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", m.get("title"));
        out.put("نص", noteText);
        out.put("عريض", m.get("bold"));
        out.put("مائل", m.get("italic"));
        out.put("تحته_خط", m.get("underline"));
        out.put("كلمات", words);
        out.put("أحرف", (long) noteText.length());
        return out;
    }
    public static Object richNoteEditor(ViewGroup parent,
                                        Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "محرر_ملاحظة_منسقة");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("__uiP", "محرر_ملاحظة_منسقة");
        m.put("title", text(a[0]));
        m.put("text", a.length > 1 ? text(a[1]) : "");
        m.put("bold", false);
        m.put("italic", false);
        m.put("underline", false);
        m.put("__cb", cb[0]);
        return shell(parent, m, "edit", text(a[0]), false, dyn -> {
            Context c = dyn.getContext();
            List<String> formats = Arrays.asList(
                    "عريض", "مائل", "تحته_خط");
            Set<String> active = new HashSet<>();
            if (Boolean.TRUE.equals(m.get("bold"))) active.add("عريض");
            if (Boolean.TRUE.equals(m.get("italic"))) active.add("مائل");
            if (Boolean.TRUE.equals(m.get("underline")))
                active.add("تحته_خط");
            chips(dyn, formats, active, 3,
                    i -> toggleRichNoteState(m, formats.get(i)));
            EditText editor = new EditText(c);
            editor.setHint("اكتب ملاحظتك هنا");
            editor.setText(text(m.get("text")));
            editor.setSelection(editor.getText().length());
            editor.setMinLines(4);
            editor.setGravity(Gravity.TOP);
            editor.setTextColor(SahlUI.TEXT);
            editor.setHintTextColor(SahlUI.TEXT_DIM);
            int style = Typeface.NORMAL;
            if (Boolean.TRUE.equals(m.get("bold"))
                    && Boolean.TRUE.equals(m.get("italic")))
                style = Typeface.BOLD_ITALIC;
            else if (Boolean.TRUE.equals(m.get("bold")))
                style = Typeface.BOLD;
            else if (Boolean.TRUE.equals(m.get("italic")))
                style = Typeface.ITALIC;
            editor.setTypeface(SahlUI.font(false), style);
            if (Boolean.TRUE.equals(m.get("underline")))
                editor.setPaintFlags(editor.getPaintFlags()
                        | android.graphics.Paint.UNDERLINE_TEXT_FLAG);
            editor.setPadding(dp(c, 14), dp(c, 12), dp(c, 14),
                    dp(c, 12));
            editor.setBackground(bg(c, SahlUI.SURFACE_HIGH, 18));
            editor.setContentDescription(text(m.get("title")));
            TextView count = label(c, "", 12.5f, SahlUI.TEXT_DIM,
                    false);
            Runnable refreshCount = () -> {
                Map<String, Object> value = noteOut(m);
                count.setText(value.get("كلمات") + " كلمة · "
                        + value.get("أحرف") + " حرف");
            };
            refreshCount.run();
            editor.addTextChangedListener(new TextWatcher() {
                @Override public void beforeTextChanged(
                        CharSequence s, int start, int count,
                        int after) {}
                @Override public void onTextChanged(
                        CharSequence s, int start, int before,
                        int count) {}
                @Override public void afterTextChanged(Editable s) {
                    String next = s.toString();
                    if (!next.equals(m.get("text"))) {
                        m.put("text", next);
                        refreshCount.run();
                        fire(m, noteOut(m));
                    }
                }
            });
            dyn.addView(editor, SahlUI.lp(dyn, 6));
            dyn.addView(count, SahlUI.lp(dyn, 2));
        });
    }
    public static Object richNoteValue(Object view) {
        return noteOut(handle(view, "محرر_ملاحظة_منسقة",
                "قيمة_ملاحظة_منسقة"));
    }
    public static Object setRichNoteText(Object view, Object value) {
        Map<String, Object> m = handle(view, "محرر_ملاحظة_منسقة",
                "عين_نص_ملاحظة_منسقة");
        String next = text(value);
        if (!next.equals(m.get("text"))) {
            m.put("text", next);
            redraw(m);
            fire(m, noteOut(m));
        }
        return noteOut(m);
    }
    private static Object toggleRichNoteState(
            Map<String, Object> m, Object format) {
        String key;
        String name = text(format);
        if (name.equals("عريض") || name.equals("bold")) key = "bold";
        else if (name.equals("مائل") || name.equals("italic"))
            key = "italic";
        else if (name.equals("تحته_خط") || name.equals("underline"))
            key = "underline";
        else throw new RuntimeException(
                "تنسيق ملاحظة لازم عريض أو مائل أو تحته_خط");
        m.put(key, !Boolean.TRUE.equals(m.get(key)));
        redraw(m);
        fire(m, noteOut(m));
        return noteOut(m);
    }
    public static Object toggleRichNoteFormat(Object view,
                                              Object format) {
        return toggleRichNoteState(handle(view,
                "محرر_ملاحظة_منسقة", "بدل_تنسيق_ملاحظة"), format);
    }
    public static Object seatPicker(ViewGroup parent,
                                    Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 5, "منتقي_مقاعد");
        int rows = (int) num(clamp(a.length > 1 ? a[1] : 5, 1, 12));
        int cols = (int) num(clamp(a.length > 2 ? a[2] : 8, 1, 16));
        Set<String> valid = new HashSet<>();
        for (int r = 0; r < rows; r++)
            for (int c = 0; c < cols; c++) valid.add(seatLabel(r, c));
        List<Object> occupied = new ArrayList<>();
        Set<String> seen = new HashSet<>();
        if (a.length > 3 && a[3] != null) {
            List<Object> raw = listOf(a[3]);
            if (raw == null)
                throw new RuntimeException(
                        "منتقي_مقاعد المشغول قائمة مقاعد");
            for (Object item : raw) {
                String seat = text(item).trim().toUpperCase(Locale.US);
                if (!valid.contains(seat))
                    throw new RuntimeException(
                            "مقعد مش موجود في الشبكة «" + seat + "»");
                if (!seen.add(seat))
                    throw new RuntimeException(
                            "مقعد مشغول مكرر «" + seat + "»");
                occupied.add(seat);
            }
        }
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("__uiP", "منتقي_مقاعد");
        m.put("title", text(a[0]));
        m.put("rows", (long) rows);
        m.put("cols", (long) cols);
        m.put("occupied", occupied);
        m.put("selected", new ArrayList<>());
        m.put("maximum", a.length > 4
                ? (long) num(clamp(a[4], 1, 20)) : 4L);
        m.put("__cb", cb[0]);
        return shell(parent, m, "apps", text(a[0]), true, dyn -> {
            Context c = dyn.getContext();
            TextView screen = label(c, "الشاشة", 12.5f,
                    SahlUI.ON_ACCENT, true);
            screen.setGravity(Gravity.CENTER);
            screen.setPadding(dp(c, 12), dp(c, 8), dp(c, 12),
                    dp(c, 8));
            screen.setBackground(SahlUI.rounded(SahlUI.ACCENT, 999, c));
            dyn.addView(screen, SahlUI.lp(dyn, 8));
            List<Object> selected =
                    (List<Object>) m.get("selected");
            List<Object> taken = (List<Object>) m.get("occupied");
            int rowCount = (int) num(m.get("rows"));
            int colCount = (int) num(m.get("cols"));
            for (int r = 0; r < rowCount; r++) {
                LinearLayout seatRow = row(c);
                for (int col = 0; col < colCount; col++) {
                    String seat = seatLabel(r, col);
                    boolean isTaken = taken.contains(seat);
                    TextView button = pill(c, seat,
                            selected.contains(seat));
                    if (isTaken) {
                        button.setAlpha(0.35f);
                        button.setContentDescription(
                                "مقعد مشغول " + seat);
                    }
                    button.setOnClickListener(v -> {
                        try { toggleSeatState(m, seat); }
                        catch (RuntimeException ignored) {}
                    });
                    LinearLayout.LayoutParams lp = weight();
                    lp.setMarginEnd(dp(c, 4));
                    seatRow.addView(button, lp);
                }
                dyn.addView(seatRow, SahlUI.lp(dyn, 4));
            }
            note(dyn, "المختار: " + selected + " · المتاح: "
                    + seatsAvailableState(m));
        });
    }
    @SuppressWarnings("unchecked")
    private static Object toggleSeatState(Map<String, Object> m,
                                          Object value) {
        String seat = text(value).trim().toUpperCase(Locale.US);
        int rows = (int) num(m.get("rows"));
        int cols = (int) num(m.get("cols"));
        Set<String> valid = new HashSet<>();
        for (int r = 0; r < rows; r++)
            for (int c = 0; c < cols; c++) valid.add(seatLabel(r, c));
        if (!valid.contains(seat))
            throw new RuntimeException("مقعد مش موجود «" + seat + "»");
        List<Object> occupied = (List<Object>) m.get("occupied");
        List<Object> selected = (List<Object>) m.get("selected");
        if (occupied.contains(seat))
            throw new RuntimeException("مقعد مشغول «" + seat + "»");
        if (selected.contains(seat)) selected.remove(seat);
        else {
            if (selected.size() >= num(m.get("maximum")))
                throw new RuntimeException(
                        "منتقي_مقاعد أقصى اختيار " + m.get("maximum"));
            selected.add(seat);
            Collections.sort(selected,
                    Comparator.comparing(SahlWaveP::text));
        }
        redraw(m);
        fire(m, new ArrayList<>(selected));
        return new ArrayList<>(selected);
    }
    public static Object seatsValue(Object view) {
        return new ArrayList<>((List<Object>) handle(view,
                "منتقي_مقاعد", "قيمة_مقاعد").get("selected"));
    }
    public static Object toggleSeat(Object view, Object seat) {
        return toggleSeatState(handle(view, "منتقي_مقاعد",
                "بدل_مقعد"), seat);
    }
    @SuppressWarnings("unchecked")
    public static Object clearSeats(Object view) {
        Map<String, Object> m = handle(view, "منتقي_مقاعد",
                "امسح_مقاعد_مختارة");
        List<Object> selected = (List<Object>) m.get("selected");
        if (!selected.isEmpty()) {
            selected.clear();
            redraw(m);
            fire(m, new ArrayList<>());
        }
        return new ArrayList<>();
    }
    @SuppressWarnings("unchecked")
    private static long seatsAvailableState(Map<String, Object> m) {
        return (long) (num(m.get("rows")) * num(m.get("cols")))
                - ((List<Object>) m.get("occupied")).size()
                - ((List<Object>) m.get("selected")).size();
    }
    public static Object seatsAvailable(Object view) {
        return seatsAvailableState(handle(view, "منتقي_مقاعد",
                "مقاعد_متاحة"));
    }

    // ---------------- جدول وطابور ومزاد ----------------
    public static Object classSchedule(ViewGroup parent,
                                       Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "جدول_حصص_أسبوعي");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("__uiP", "جدول_حصص_أسبوعي");
        m.put("value", validateSchedule(a[0]));
        m.put("__cb", cb[0]);
        return shell(parent, m, "schedule", "جدول حصص أسبوعي",
                false, dyn -> {
                    for (Map<String, Object> entry
                            : maps(m, "value")) {
                        String subtitle = entry.get("يوم") + " · "
                                + entry.get("بداية") + "–"
                                + entry.get("نهاية")
                                + (text(entry.get("مكان")).isEmpty()
                                        ? "" : " · "
                                                + entry.get("مكان"));
                        itemRow(dyn, text(entry.get("مادة")), subtitle,
                                "حذف", () -> removeScheduleState(m,
                                        entry.get("مادة")));
                    }
                });
    }
    public static Object scheduleValue(Object view) {
        return copyMaps(maps(handle(view, "جدول_حصص_أسبوعي",
                "قيمة_جدول_حصص"), "value"));
    }
    public static Object addScheduleEntry(Object view, Object value) {
        Map<String, Object> m = handle(view, "جدول_حصص_أسبوعي",
                "ضف_حصة_جدول");
        Map<String, Object> entry = scheduleEntry(value);
        List<Map<String, Object>> entries = maps(m, "value");
        for (Map<String, Object> e : entries)
            if (e.get("يوم").equals(entry.get("يوم"))
                    && e.get("مادة").equals(entry.get("مادة"))
                    && e.get("بداية").equals(entry.get("بداية")))
                throw new RuntimeException(
                        "حصة جدول_حصص_أسبوعي مكررة");
        if (entries.size() >= 40)
            throw new RuntimeException(
                    "جدول_حصص_أسبوعي وصل 40 حصة");
        entries.add(entry);
        sortSchedule(entries);
        redraw(m);
        fire(m, copyMaps(entries));
        return copyMaps(entries);
    }
    private static Object removeScheduleState(
            Map<String, Object> m, Object value) {
        List<Map<String, Object>> entries = maps(m, "value");
        int index = indexOf(titlesOf(entries, "مادة"), value, "حصة");
        entries.remove(index);
        redraw(m);
        fire(m, copyMaps(entries));
        return copyMaps(entries);
    }
    public static Object removeScheduleEntry(Object view,
                                             Object value) {
        return removeScheduleState(handle(view,
                "جدول_حصص_أسبوعي", "احذف_حصة_جدول"), value);
    }
    public static Object scheduleDay(Object view, Object dayValue) {
        Map<String, Object> m = handle(view, "جدول_حصص_أسبوعي",
                "حصص_يوم");
        String day = text(dayValue);
        if (!Arrays.asList(WEEKDAYS).contains(day))
            throw new RuntimeException(
                    "يوم حصص مش معروف «" + day + "»");
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map<String, Object> e : maps(m, "value"))
            if (day.equals(e.get("يوم"))) out.add(e);
        return copyMaps(out);
    }
    public static Object smartQueue(ViewGroup parent,
                                    Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "قائمة_انتظار_ذكية");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("__uiP", "قائمة_انتظار_ذكية");
        m.put("value", validateQueue(a[0]));
        m.put("__cb", cb[0]);
        return shell(parent, m, "person", "قائمة انتظار ذكية",
                true, dyn -> {
                    List<Map<String, Object>> people = maps(m, "value");
                    if (people.isEmpty()) {
                        note(dyn, "مفيش حد منتظر دلوقتي");
                        return;
                    }
                    note(dyn, "التالي: " + people.get(0).get("اسم")
                            + " · المنتظرين: " + people.size());
                    for (Map<String, Object> person : people)
                        itemRow(dyn, text(person.get("اسم")),
                                "أولوية " + person.get("أولوية")
                                        + (text(person.get("سبب"))
                                                .isEmpty() ? ""
                                                : " · " + person
                                                        .get("سبب")),
                                "حذف", () -> removeQueueState(m,
                                        person.get("اسم")));
                    TextView call = pill(dyn.getContext(),
                            "نادي التالي", true);
                    call.setOnClickListener(v -> callNextQueueState(m));
                    dyn.addView(call, SahlUI.lp(dyn, 6));
                });
    }
    public static Object queueValue(Object view) {
        return copyMaps(maps(handle(view, "قائمة_انتظار_ذكية",
                "قيمة_طابور"), "value"));
    }
    private static void sortQueue(List<Map<String, Object>> people) {
        people.sort((a, b) -> Double.compare(
                num(b.get("أولوية")), num(a.get("أولوية"))));
    }
    public static Object addToQueue(Object view, Object value) {
        Map<String, Object> m = handle(view, "قائمة_انتظار_ذكية",
                "ضف_لطابور");
        Map<String, Object> person = queuePerson(value);
        List<Map<String, Object>> people = maps(m, "value");
        for (Map<String, Object> p : people)
            if (p.get("اسم").equals(person.get("اسم")))
                throw new RuntimeException(
                        "اسم قائمة_انتظار_ذكية مكرر");
        if (people.size() >= 50)
            throw new RuntimeException("قائمة_انتظار_ذكية وصلت 50");
        people.add(person);
        sortQueue(people);
        redraw(m);
        fire(m, copyMaps(people));
        return copyMaps(people);
    }
    private static Object removeQueueState(Map<String, Object> m,
                                           Object value) {
        List<Map<String, Object>> people = maps(m, "value");
        people.remove(indexOf(titlesOf(people, "اسم"), value,
                "منتظر"));
        redraw(m);
        fire(m, copyMaps(people));
        return copyMaps(people);
    }
    public static Object removeFromQueue(Object view, Object value) {
        return removeQueueState(handle(view, "قائمة_انتظار_ذكية",
                "احذف_من_طابور"), value);
    }
    public static Object queueNext(Object view) {
        List<Map<String, Object>> people = maps(handle(view,
                "قائمة_انتظار_ذكية", "التالي_في_طابور"), "value");
        return people.isEmpty() ? "" : people.get(0).get("اسم");
    }
    private static Object callNextQueueState(
            Map<String, Object> m) {
        List<Map<String, Object>> people = maps(m, "value");
        if (people.isEmpty()) return "";
        String name = text(people.remove(0).get("اسم"));
        redraw(m);
        fire(m, copyMaps(people));
        return name;
    }
    public static Object callNextQueue(Object view) {
        return callNextQueueState(handle(view,
                "قائمة_انتظار_ذكية", "نادي_التالي_طابور"));
    }
    public static Object queueWaiting(Object view) {
        return (long) maps(handle(view, "قائمة_انتظار_ذكية",
                "عدد_منتظرين"), "value").size();
    }
    private static Map<String, Object> auctionOut(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", m.get("title"));
        out.put("أعلى_مزايدة", m.get("current"));
        out.put("زيادة_دنيا", m.get("increment"));
        out.put("مزايدات", m.get("bids"));
        out.put("أقل_مزايدة_تالية", norm(
                num(m.get("current")) + num(m.get("increment"))));
        return out;
    }
    public static Object calmAuction(ViewGroup parent,
                                     Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 3, "مزاد_هادي");
        double current = a.length > 1 ? num(a[1]) : 0;
        double increment = a.length > 2 ? num(a[2]) : 10;
        if (current < 0 || increment <= 0)
            throw new RuntimeException(
                    "مزاد_هادي الحالي ماينفعش سالب والزيادة موجبة");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("__uiP", "مزاد_هادي");
        m.put("title", text(a[0]));
        m.put("current", norm(current));
        m.put("increment", norm(increment));
        m.put("bids", 0L);
        m.put("__cb", cb[0]);
        return shell(parent, m, "bolt", text(a[0]), true, dyn -> {
            Context c = dyn.getContext();
            TextView price = label(c,
                    text(m.get("current")) + " ج.م", 28f,
                    SahlUI.ACCENT, true);
            price.setGravity(Gravity.CENTER);
            dyn.addView(price, SahlUI.lp(dyn, 4));
            note(dyn, "أقل مزايدة تالية: "
                    + auctionOut(m).get("أقل_مزايدة_تالية")
                    + " ج.م · " + m.get("bids") + " مزايدة");
            LinearLayout controls = row(c);
            TextView bid = pill(c, "زايد بالحد الأدنى", true);
            bid.setOnClickListener(v -> placeBidState(m,
                    num(m.get("current")) + num(m.get("increment"))));
            TextView bigBid = pill(c, "زايد خمس أضعاف", false);
            bigBid.setOnClickListener(v -> placeBidState(m,
                    num(m.get("current"))
                            + num(m.get("increment")) * 5));
            LinearLayout.LayoutParams lp = weight();
            lp.setMarginEnd(dp(c, 8));
            controls.addView(bid, lp);
            controls.addView(bigBid, weight());
            dyn.addView(controls, SahlUI.lp(dyn, 6));
        });
    }
    public static Object auctionValue(Object view) {
        return auctionOut(handle(view, "مزاد_هادي", "قيمة_مزاد"));
    }
    private static Object placeBidState(Map<String, Object> m,
                                        Object value) {
        double amount = num(value);
        double minimum = num(m.get("current"))
                + num(m.get("increment"));
        if (amount < minimum)
            throw new RuntimeException(
                    "مزايدة أقل من الحد الأدنى " + text(norm(minimum)));
        m.put("current", norm(amount));
        m.put("bids", (long) num(m.get("bids")) + 1);
        redraw(m);
        fire(m, auctionOut(m));
        return auctionOut(m);
    }
    public static Object placeBid(Object view, Object value) {
        return placeBidState(handle(view, "مزاد_هادي",
                "زايد_مزاد"), value);
    }
    public static Object setAuctionIncrement(Object view,
                                             Object value) {
        Map<String, Object> m = handle(view, "مزاد_هادي",
                "عين_زيادة_مزاد");
        double increment = num(value);
        if (increment <= 0)
            throw new RuntimeException(
                    "زيادة مزاد_هادي لازم موجبة");
        if (!norm(increment).equals(m.get("increment"))) {
            m.put("increment", norm(increment));
            redraw(m);
            fire(m, auctionOut(m));
        }
        return auctionOut(m);
    }

    // ---------------- أهداف وعادة ووجبات ومباراة ----------------
    public static Object weeklyGoalsBoard(ViewGroup parent,
                                          Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "لوحة_أهداف_أسبوعية");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("__uiP", "لوحة_أهداف_أسبوعية");
        m.put("value", validateGoals(a[0]));
        m.put("__cb", cb[0]);
        return shell(parent, m, "star", "أهداف الأسبوع", true, dyn -> {
            for (Map<String, Object> goal : maps(m, "value")) {
                Context c = dyn.getContext();
                LinearLayout box = new LinearLayout(c);
                box.setOrientation(LinearLayout.VERTICAL);
                box.setPadding(dp(c, 12), dp(c, 10), dp(c, 12),
                        dp(c, 10));
                box.setBackground(bg(c, SahlUI.SURFACE_HIGH, 16));
                LinearLayout top = row(c);
                top.addView(icon(c, text(goal.get("أيقونة")), 20,
                        SahlUI.ACCENT));
                TextView title = label(c, text(goal.get("عنوان")),
                        14f, SahlUI.TEXT, true);
                LinearLayout.LayoutParams titleLp = weight();
                titleLp.setMarginStart(dp(c, 8));
                top.addView(title, titleLp);
                top.addView(label(c, goal.get("حالي") + "/"
                        + goal.get("هدف"), 13f, SahlUI.TEXT_DIM,
                        false));
                box.addView(top);
                LinearLayout track = new LinearLayout(c);
                track.setBackground(SahlUI.rounded(
                        SahlUI.OUTLINE, 999, c));
                View fill = new View(c);
                fill.setBackground(SahlUI.rounded(
                        SahlUI.ACCENT, 999, c));
                float fraction = (float) Math.max(0.02,
                        num(goal.get("نسبة")) / 100);
                track.addView(fill, new LinearLayout.LayoutParams(
                        0, dp(c, 8), fraction));
                track.addView(new View(c),
                        new LinearLayout.LayoutParams(
                                0, dp(c, 8), 1 - fraction));
                box.addView(track, SahlUI.lp(box, 8));
                LinearLayout controls = row(c);
                TextView minus = pill(c, "نقص", false);
                minus.setOnClickListener(v -> addGoalState(m,
                        goal.get("عنوان"), -1));
                TextView plus = pill(c, "زود", true);
                plus.setOnClickListener(v -> addGoalState(m,
                        goal.get("عنوان"), 1));
                LinearLayout.LayoutParams lp = weight();
                lp.setMarginEnd(dp(c, 8));
                controls.addView(minus, lp);
                controls.addView(plus, weight());
                box.addView(controls, SahlUI.lp(box, 6));
                dyn.addView(box, SahlUI.lp(dyn, 6));
            }
            note(dyn, "إنجاز الأسبوع: "
                    + weeklyGoalsPercentState(m) + "%");
        });
    }
    public static Object weeklyGoalsValue(Object view) {
        return copyMaps(maps(handle(view, "لوحة_أهداف_أسبوعية",
                "قيمة_أهداف_أسبوعية"), "value"));
    }
    private static Map<String, Object> goalAt(
            Map<String, Object> m, Object value) {
        List<Map<String, Object>> goals = maps(m, "value");
        return goals.get(indexOf(titlesOf(goals, "عنوان"), value,
                "هدف"));
    }
    private static Object setGoalState(Map<String, Object> m,
                                       Map<String, Object> goal,
                                       Object value) {
        Object next = clamp(value, 0, num(goal.get("هدف")));
        if (!next.equals(goal.get("حالي"))) {
            goal.put("حالي", next);
            goal.put("نسبة", round1(
                    num(next) / num(goal.get("هدف")) * 100));
            redraw(m);
            fire(m, copyMaps(maps(m, "value")));
        }
        return copyMaps(maps(m, "value"));
    }
    private static Object addGoalState(Map<String, Object> m,
                                       Object title, double delta) {
        Map<String, Object> goal = goalAt(m, title);
        return setGoalState(m, goal, num(goal.get("حالي")) + delta);
    }
    public static Object addWeeklyGoal(Object view, Object title,
                                       Object... rest) {
        Map<String, Object> m = handle(view, "لوحة_أهداف_أسبوعية",
                "زود_هدف_أسبوعي");
        return addGoalState(m, title,
                rest.length > 0 ? num(rest[0]) : 1);
    }
    public static Object setWeeklyGoal(Object view, Object title,
                                       Object value) {
        Map<String, Object> m = handle(view, "لوحة_أهداف_أسبوعية",
                "عين_تقدم_هدف");
        return setGoalState(m, goalAt(m, title), value);
    }
    private static Object weeklyGoalsPercentState(
            Map<String, Object> m) {
        double total = 0, done = 0;
        for (Map<String, Object> goal : maps(m, "value")) {
            total += num(goal.get("هدف"));
            done += num(goal.get("حالي"));
        }
        return total == 0 ? 0L : round1(done / total * 100);
    }
    public static Object weeklyGoalsPercent(Object view) {
        return weeklyGoalsPercentState(handle(view,
                "لوحة_أهداف_أسبوعية", "نسبة_أهداف_أسبوعية"));
    }
    public static Object weeklyGoalsDone(Object view) {
        long done = 0;
        for (Map<String, Object> goal : maps(handle(view,
                "لوحة_أهداف_أسبوعية", "أهداف_مكتملة"), "value"))
            if (num(goal.get("حالي")) >= num(goal.get("هدف")))
                done++;
        return done;
    }
    @SuppressWarnings("unchecked")
    private static Map<String, Object> habitOut(
            Map<String, Object> m) {
        List<Object> days = (List<Object>) m.get("days");
        Map<String, Object> stats =
                (Map<String, Object>) habitStreaks(days);
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("عنوان", m.get("title"));
        out.put("أيام", new ArrayList<>(days));
        out.put("سلسلة_حالية", stats.get("حالية"));
        out.put("أطول_سلسلة", stats.get("أطول"));
        out.put("نسبة", stats.get("نسبة"));
        return out;
    }
    public static Object habitStreak(ViewGroup parent,
                                     Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "متتبع_عادة_سلسلة");
        List<Object> days = validateHabitDays(a.length > 1 ? a[1]
                : Arrays.asList(false, false, false, false, false,
                        false, false));
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("__uiP", "متتبع_عادة_سلسلة");
        m.put("title", text(a[0]));
        m.put("days", days);
        m.put("__cb", cb[0]);
        return shell(parent, m, "check_circle", text(a[0]), false,
                dyn -> {
                    List<Object> current =
                            (List<Object>) m.get("days");
                    List<String> titles = new ArrayList<>();
                    Set<String> selected = new HashSet<>();
                    for (int i = 0; i < current.size(); i++) {
                        String title = String.valueOf(i + 1);
                        titles.add(title);
                        if (Boolean.TRUE.equals(current.get(i)))
                            selected.add(title);
                    }
                    chips(dyn, titles, selected, 7,
                            i -> toggleHabitState(m, i));
                    Map<String, Object> value = habitOut(m);
                    note(dyn, "السلسلة الحالية: "
                            + value.get("سلسلة_حالية")
                            + " · الأطول: " + value.get("أطول_سلسلة")
                            + " · " + value.get("نسبة") + "%");
                });
    }
    public static Object habitValue(Object view) {
        return habitOut(handle(view, "متتبع_عادة_سلسلة",
                "قيمة_عادة"));
    }
    @SuppressWarnings("unchecked")
    private static Object toggleHabitState(Map<String, Object> m,
                                           int index) {
        List<Object> days = (List<Object>) m.get("days");
        if (index < 0 || index >= days.size())
            throw new RuntimeException("موضع يوم عادة بره النطاق");
        days.set(index, !Boolean.TRUE.equals(days.get(index)));
        redraw(m);
        fire(m, habitOut(m));
        return habitOut(m);
    }
    public static Object toggleHabitDay(Object view, Object index) {
        return toggleHabitState(handle(view, "متتبع_عادة_سلسلة",
                "بدل_يوم_عادة"), (int) num(index));
    }
    public static Object setHabitDays(Object view, Object value) {
        Map<String, Object> m = handle(view, "متتبع_عادة_سلسلة",
                "عين_أيام_عادة");
        List<Object> days = validateHabitDays(value);
        if (!days.equals(m.get("days"))) {
            m.put("days", days);
            redraw(m);
            fire(m, habitOut(m));
        }
        return habitOut(m);
    }
    public static Object habitCurrentStreak(Object view) {
        return habitOut(handle(view, "متتبع_عادة_سلسلة",
                "سلسلة_حالية_عادة")).get("سلسلة_حالية");
    }
    public static Object mealPlanner(ViewGroup parent,
                                     Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "مخطط_وجبات_أسبوعي");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("__uiP", "مخطط_وجبات_أسبوعي");
        m.put("value", validateMeals(a[0]));
        m.put("__cb", cb[0]);
        return shell(parent, m, "schedule", "وجبات الأسبوع", false,
                dyn -> {
                    for (Map<String, Object> entry
                            : maps(m, "value")) {
                        String subtitle = "فطار: "
                                + emptyDash(entry.get("فطار"))
                                + " · غدا: "
                                + emptyDash(entry.get("غدا"))
                                + " · عشا: "
                                + emptyDash(entry.get("عشا"));
                        itemRow(dyn, text(entry.get("يوم")), subtitle,
                                "مسح", () -> clearMealDayState(m,
                                        entry.get("يوم")));
                    }
                    note(dyn, "وجبات مملوءة: "
                            + mealsFilledState(m));
                });
    }
    private static String emptyDash(Object value) {
        String s = text(value);
        return s.isEmpty() ? "—" : s;
    }
    public static Object mealsValue(Object view) {
        return copyMaps(maps(handle(view, "مخطط_وجبات_أسبوعي",
                "قيمة_وجبات"), "value"));
    }
    private static Map<String, Object> mealDay(
            Map<String, Object> m, String day, boolean create) {
        if (!Arrays.asList(WEEKDAYS).contains(day))
            throw new RuntimeException(
                    "يوم وجبات مش معروف «" + day + "»");
        for (Map<String, Object> entry : maps(m, "value"))
            if (day.equals(entry.get("يوم"))) return entry;
        if (!create)
            throw new RuntimeException(
                    "يوم وجبات مش موجود «" + day + "»");
        Map<String, Object> entry = new LinkedHashMap<>();
        entry.put("يوم", day);
        entry.put("فطار", "");
        entry.put("غدا", "");
        entry.put("عشا", "");
        List<Map<String, Object>> entries = maps(m, "value");
        entries.add(entry);
        List<String> order = Arrays.asList(WEEKDAYS);
        entries.sort(Comparator.comparingInt(
                e -> order.indexOf(text(e.get("يوم")))));
        return entry;
    }
    public static Object setMeal(Object view, Object dayValue,
                                 Object mealValue, Object value) {
        Map<String, Object> m = handle(view, "مخطط_وجبات_أسبوعي",
                "عين_وجبة");
        String mealName = text(mealValue);
        String meal;
        if (mealName.equals("فطار") || mealName.equals("breakfast"))
            meal = "فطار";
        else if (mealName.equals("غدا") || mealName.equals("lunch"))
            meal = "غدا";
        else if (mealName.equals("عشا") || mealName.equals("dinner"))
            meal = "عشا";
        else throw new RuntimeException(
                "وجبة لازم فطار أو غدا أو عشا");
        Map<String, Object> entry =
                mealDay(m, text(dayValue), true);
        String next = text(value);
        if (!next.equals(entry.get(meal))) {
            entry.put(meal, next);
            redraw(m);
            fire(m, copyMaps(maps(m, "value")));
        }
        return copyMaps(maps(m, "value"));
    }
    private static Object clearMealDayState(Map<String, Object> m,
                                            Object dayValue) {
        Map<String, Object> entry =
                mealDay(m, text(dayValue), false);
        boolean filled = false;
        for (String key : Arrays.asList("فطار", "غدا", "عشا"))
            if (!text(entry.get(key)).isEmpty()) filled = true;
        if (filled) {
            for (String key : Arrays.asList("فطار", "غدا", "عشا"))
                entry.put(key, "");
            redraw(m);
            fire(m, copyMaps(maps(m, "value")));
        }
        return copyMaps(maps(m, "value"));
    }
    public static Object clearMealDay(Object view, Object day) {
        return clearMealDayState(handle(view,
                "مخطط_وجبات_أسبوعي", "امسح_يوم_وجبات"), day);
    }
    private static long mealsFilledState(Map<String, Object> m) {
        long filled = 0;
        for (Map<String, Object> entry : maps(m, "value"))
            for (String key : Arrays.asList("فطار", "غدا", "عشا"))
                if (!text(entry.get(key)).isEmpty()) filled++;
        return filled;
    }
    public static Object mealsFilled(Object view) {
        return mealsFilledState(handle(view,
                "مخطط_وجبات_أسبوعي", "وجبات_مملوءة"));
    }
    @SuppressWarnings("unchecked")
    private static Map<String, Object> matchOut(
            Map<String, Object> m) {
        long minute = (long) num(m.get("minute"));
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("مضيف", m.get("home"));
        out.put("ضيف", m.get("away"));
        out.put("أهداف_مضيف", m.get("home_goals"));
        out.put("أهداف_ضيف", m.get("away_goals"));
        out.put("دقيقة", m.get("minute"));
        out.put("حالة", minute == 0 ? "لم تبدأ"
                : minute >= 90 ? "انتهت" : "جارية");
        out.put("أحداث",
                new ArrayList<>((List<Object>) m.get("events")));
        return out;
    }
    public static Object liveMatchCard(ViewGroup parent,
                                       Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 2, 3, "بطاقة_مباراة_مباشرة");
        String home = text(a[0]), away = text(a[1]);
        if (home.isEmpty() || away.isEmpty() || home.equals(away))
            throw new RuntimeException(
                    "بطاقة_مباراة_مباشرة لازم فريقين مختلفين");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("__uiP", "بطاقة_مباراة_مباشرة");
        m.put("home", home);
        m.put("away", away);
        m.put("home_goals", 0L);
        m.put("away_goals", 0L);
        m.put("minute", a.length > 2
                ? (long) num(clamp(a[2], 0, 120)) : 0L);
        m.put("events", new ArrayList<>());
        m.put("__cb", cb[0]);
        return shell(parent, m, "bolt", "بطاقة مباراة", true, dyn -> {
            Context c = dyn.getContext();
            Map<String, Object> value = matchOut(m);
            TextView score = label(c,
                    value.get("مضيف") + "  "
                            + value.get("أهداف_مضيف") + " - "
                            + value.get("أهداف_ضيف") + "  "
                            + value.get("ضيف"),
                    22f, SahlUI.TEXT, true);
            score.setGravity(Gravity.CENTER);
            dyn.addView(score, SahlUI.lp(dyn, 4));
            note(dyn, value.get("حالة") + " · الدقيقة "
                    + value.get("دقيقة"));
            LinearLayout goals = row(c);
            TextView homeGoal = pill(c,
                    "هدف " + value.get("مضيف"), true);
            homeGoal.setOnClickListener(v -> scoreGoalState(m,
                    "مضيف"));
            TextView awayGoal = pill(c,
                    "هدف " + value.get("ضيف"), false);
            awayGoal.setOnClickListener(v -> scoreGoalState(m,
                    "ضيف"));
            LinearLayout.LayoutParams lp = weight();
            lp.setMarginEnd(dp(c, 8));
            goals.addView(homeGoal, lp);
            goals.addView(awayGoal, weight());
            dyn.addView(goals, SahlUI.lp(dyn, 6));
            LinearLayout controls = row(c);
            TextView advance = pill(c, "قدم 5 دقائق", false);
            advance.setOnClickListener(v -> advanceMatchState(m, 5));
            TextView reset = pill(c, "تصفير", false);
            reset.setOnClickListener(v -> resetMatchState(m));
            LinearLayout.LayoutParams lp2 = weight();
            lp2.setMarginEnd(dp(c, 8));
            controls.addView(advance, lp2);
            controls.addView(reset, weight());
            dyn.addView(controls, SahlUI.lp(dyn, 6));
            List<Object> events = (List<Object>) value.get("أحداث");
            if (!events.isEmpty())
                note(dyn, String.join(" · ",
                        events.stream().map(SahlWaveP::text)
                                .collect(java.util.stream.Collectors
                                        .toList())));
        });
    }
    public static Object matchValue(Object view) {
        return matchOut(handle(view, "بطاقة_مباراة_مباشرة",
                "قيمة_مباراة"));
    }
    @SuppressWarnings("unchecked")
    private static Object scoreGoalState(Map<String, Object> m,
                                         Object sideValue) {
        String side = text(sideValue);
        String scorer;
        if (side.equals("مضيف") || side.equals("home")
                || side.equals(m.get("home"))) {
            m.put("home_goals", (long) num(m.get("home_goals")) + 1);
            scorer = text(m.get("home"));
        } else if (side.equals("ضيف") || side.equals("away")
                || side.equals(m.get("away"))) {
            m.put("away_goals", (long) num(m.get("away_goals")) + 1);
            scorer = text(m.get("away"));
        } else {
            throw new RuntimeException(
                    "هدف مباراة لازم مضيف أو ضيف أو اسم فريق");
        }
        ((List<Object>) m.get("events")).add(
                "هدف " + scorer + " " + m.get("minute") + "'");
        redraw(m);
        fire(m, matchOut(m));
        return matchOut(m);
    }
    public static Object scoreMatchGoal(Object view, Object side) {
        return scoreGoalState(handle(view, "بطاقة_مباراة_مباشرة",
                "سجل_هدف_مباراة"), side);
    }
    private static Object advanceMatchState(Map<String, Object> m,
                                            long delta) {
        long minute = (long) num(clamp(
                num(m.get("minute")) + delta, 0, 120));
        if (minute != (long) num(m.get("minute"))) {
            m.put("minute", minute);
            redraw(m);
            fire(m, matchOut(m));
        }
        return matchOut(m);
    }
    public static Object advanceMatchMinute(Object view,
                                            Object... rest) {
        return advanceMatchState(handle(view,
                "بطاقة_مباراة_مباشرة", "قدم_دقيقة_مباراة"),
                rest.length > 0 ? (long) num(rest[0]) : 1);
    }
    @SuppressWarnings("unchecked")
    private static Object resetMatchState(Map<String, Object> m) {
        List<Object> events = (List<Object>) m.get("events");
        if (num(m.get("home_goals")) != 0
                || num(m.get("away_goals")) != 0
                || num(m.get("minute")) != 0 || !events.isEmpty()) {
            m.put("home_goals", 0L);
            m.put("away_goals", 0L);
            m.put("minute", 0L);
            events.clear();
            redraw(m);
            fire(m, matchOut(m));
        }
        return matchOut(m);
    }
    public static Object resetMatch(Object view) {
        return resetMatchState(handle(view, "بطاقة_مباراة_مباشرة",
                "صفر_مباراة"));
    }
    public static Object matchScoreText(Object view) {
        Map<String, Object> value = matchOut(handle(view,
                "بطاقة_مباراة_مباشرة", "نتيجة_مباراة"));
        return value.get("مضيف") + " " + value.get("أهداف_مضيف")
                + " - " + value.get("أهداف_ضيف") + " "
                + value.get("ضيف");
    }
}
