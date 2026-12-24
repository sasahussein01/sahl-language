package com.sahl.runtime;

import android.animation.ValueAnimator;
import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.RippleDrawable;
import android.os.Handler;
import android.os.Looper;
import android.text.Editable;
import android.text.TextWatcher;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;
import android.view.animation.LinearInterpolator;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.HorizontalScrollView;
import android.widget.LinearLayout;
import android.widget.NumberPicker;
import android.widget.TextView;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * موجة 39 — أندرويد وتصميم: ورقة سفلية زجاجية، شريط بحث زجاجي،
 * مؤشر صفحة زجاجي، بطاقة سحب للحذف مع استعادة، شريط تقدم متموج،
 * مقياس حرارة، رقائق أيقونات، قائمة أفقية بطاقات، مبدل أيقونة،
 * زر نبضي، تلميح زجاجي، منتقي رقم عجلة (NumberPicker نظامي)،
 * شريط إحصائيات مصغر، بطاقة عد تنازلي بمؤقت حقيقي.
 * نفس دلالات sahl_lang/wave39_android.py.
 * حدود: «زجاجي» سطح شفاف هادي بحدود وظل، مش ضبابية خلفية
 * (دي زجاج_سائل موجة 13). الحركة بتحترم تقليل حركة النظام.
 */
public final class SahlWave39 {
    private SahlWave39() {}

    private static int dp(Context c, float v) { return SahlUI.dp(c, v); }
    private static String text(Object v) { return SahlRT.text(v); }
    private static double num(Object v) {
        return v instanceof Number ? SahlRT.num(v) : 0;
    }
    private static Object norm(double v) {
        return v == Math.floor(v) && Math.abs(v) < 9e15
                ? (Object) (long) v : (Object) v;
    }
    private static boolean truthy(Object v) {
        if (v instanceof Boolean) return (Boolean) v;
        if (v instanceof Number) return num(v) != 0;
        return v != null && !text(v).isEmpty();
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
            if (kind.equals(m.get("__ui39"))) return m;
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
    private static void setValue(Map<String, Object> m, String key,
                                 Object value) {
        Object old = m.get(key);
        if (old == null ? value != null : !old.equals(value)) {
            m.put(key, value);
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
    private static GradientDrawable glassBg(Context c, float radius) {
        int surface = SahlUI.SURFACE;
        int translucent = Color.argb(214, Color.red(surface),
                Color.green(surface), Color.blue(surface));
        GradientDrawable g = SahlUI.rounded(translucent, radius, c);
        int outline = SahlUI.OUTLINE;
        g.setStroke(dp(c, 1), Color.argb(170, Color.red(outline),
                Color.green(outline), Color.blue(outline)));
        return g;
    }
    private static LinearLayout card(ViewGroup parent, boolean glass) {
        Context c = parent.getContext();
        LinearLayout box = new LinearLayout(c);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(dp(c, 16), dp(c, 14), dp(c, 16), dp(c, 16));
        box.setBackground(glass ? glassBg(c, SahlUI.GLASS_RADIUS)
                : bg(c, SahlUI.SURFACE, SahlUI.RADIUS));
        SahlUI.softShadow(box, SahlUI.ELEVATION);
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

    // ---------------- دوال نقية (مفسر = Java بالحرف) ----------------
    public static Object shortDuration(Object seconds) {
        long total = Math.max(0, (long) num(seconds));
        long h = total / 3600, m = (total % 3600) / 60, s = total % 60;
        if (h > 0)
            return h + ":" + String.format("%02d:%02d", m, s);
        return m + ":" + String.format("%02d", s);
    }
    public static Object wordCount(Object textObj) {
        String t = text(textObj).trim();
        if (t.isEmpty()) return 0L;
        return (long) t.split("\\s+").length;
    }
    private static int mixChannel(int a, int b, double t) {
        return (int) Math.floor(a + (b - a) * t + 0.5);
    }
    public static Object heatColor(Object value, Object lo, Object hi) {
        double a = num(lo), b = num(hi);
        double t = b == a ? 0
                : Math.max(0, Math.min(1, (num(value) - a) / (b - a)));
        int[] cold = {0x4E, 0x8A, 0x74}, mid = {0xD9, 0xA4, 0x41},
                hot = {0xB3, 0x54, 0x3F};
        int[] from, to;
        double u;
        if (t <= 0.5) { from = cold; to = mid; u = t * 2; }
        else { from = mid; to = hot; u = (t - 0.5) * 2; }
        return String.format("#%02X%02X%02X",
                mixChannel(from[0], to[0], u),
                mixChannel(from[1], to[1], u),
                mixChannel(from[2], to[2], u));
    }
    public static Object wrapIndex(Object index, Object count) {
        long n = (long) num(count);
        if (n <= 0) return -1L;
        return Math.floorMod((long) num(index), n);
    }
    public static Object android39Components() {
        return new ArrayList<>(Arrays.asList(
                "ورقة_سفلية_زجاجية", "شريط_بحث_زجاجي",
                "مؤشر_صفحة_زجاجي", "بطاقة_سحب_للحذف",
                "شريط_تقدم_متموج", "مقياس_حرارة", "رقائق_أيقونات",
                "قائمة_أفقية_بطاقات", "مبدل_أيقونة", "زر_نبضي",
                "تلميح_زجاجي", "منتقي_رقم_عجلة",
                "شريط_إحصائيات_مصغر", "بطاقة_عد_تنازلي"));
    }

    // ---------------- تحقق قوائم ----------------
    private static List<Map<String, Object>> validateItems(
            Object value, int lo, int hi, String error,
            boolean withBody, boolean withStat) {
        if (!(value instanceof List)
                || ((List<?>) value).size() < lo
                || ((List<?>) value).size() > hi)
            throw new RuntimeException(error);
        List<Map<String, Object>> out = new ArrayList<>();
        for (Object item : (List<?>) value) {
            String title = "", body = "", iconName = "apps";
            Object stat = "";
            if (item instanceof Map) {
                Map<?, ?> im = (Map<?, ?>) item;
                title = text(im.containsKey("عنوان")
                        ? im.get("عنوان") : im.get("title"));
                body = text(im.containsKey("نص") ? im.get("نص")
                        : im.containsKey("body") ? im.get("body")
                        : im.get("وصف"));
                Object ic = im.containsKey("أيقونة")
                        ? im.get("أيقونة") : im.get("icon");
                if (ic != null && !text(ic).isEmpty())
                    iconName = text(ic);
                Object sv = im.containsKey("قيمة")
                        ? im.get("قيمة") : im.get("value");
                if (sv != null) stat = sv;
            } else if (item instanceof List) {
                List<?> li = (List<?>) item;
                if (!li.isEmpty()) title = text(li.get(0));
                if (li.size() > 1) body = text(li.get(1));
            } else title = text(item);
            if (title.isEmpty())
                throw new RuntimeException("عنصر من غير عنوان: " + error);
            Map<String, Object> entry = new LinkedHashMap<>();
            entry.put("عنوان", title);
            if (withBody) entry.put("نص", body);
            if (withStat) entry.put("قيمة", stat);
            entry.put("أيقونة", iconName);
            out.add(entry);
        }
        return out;
    }
    private static int indexOf(List<Map<String, Object>> items,
                               Object value, String label) {
        if (value instanceof String
                && !text(value).trim().matches("-?\\d+")) {
            for (int i = 0; i < items.size(); i++)
                if (text(value).equals(text(items.get(i).get("عنوان"))))
                    return i;
            throw new RuntimeException(
                    label + " مش موجود «" + text(value) + "»");
        }
        return Math.max(0, Math.min(items.size() - 1,
                (int) num(value)));
    }

    // ---------------- ورقة سفلية زجاجية ----------------
    public static View glassBottomSheet(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        Object[] args = splitCb(a, cb);
        arity(args, 2, 2, "ورقة_سفلية_زجاجية");
        List<Map<String, Object>> items = validateItems(args[1], 1, 12,
                "ورقة_سفلية_زجاجية بتاخد قائمة من اختيار لـ12 اختياراً",
                false, false);
        Context c = parent.getContext();
        LinearLayout box = card(parent, true);
        Map<String, Object> m = state(box);
        m.put("__ui39", "ورقة_سفلية_زجاجية");
        m.put("items", items);
        m.put("value", "");
        m.put("open", Boolean.FALSE);
        m.put("__cb", cb[0]);
        View handleBar = new View(c);
        LinearLayout.LayoutParams hp = new LinearLayout.LayoutParams(
                dp(c, 44), dp(c, 5));
        hp.gravity = Gravity.CENTER_HORIZONTAL;
        handleBar.setLayoutParams(hp);
        handleBar.setBackground(SahlUI.rounded(SahlUI.OUTLINE, 999, c));
        box.addView(handleBar);
        LinearLayout head = row(c);
        head.setPadding(0, dp(c, 10), 0, dp(c, 4));
        head.setMinimumHeight(dp(c, 48));
        TextView title = label(c, text(args[0]), 16, SahlUI.TEXT, true);
        head.addView(title, weight());
        View chevron = icon(c, "expand_more", 24, SahlUI.ACCENT);
        head.addView(chevron);
        head.setContentDescription(text(args[0]));
        box.addView(head);
        LinearLayout list = new LinearLayout(c);
        list.setOrientation(LinearLayout.VERTICAL);
        list.setVisibility(View.GONE);
        box.addView(list);
        m.put("__list", list);
        m.put("__chevron", chevron);
        for (int i = 0; i < items.size(); i++) {
            Map<String, Object> item = items.get(i);
            LinearLayout r = row(c);
            r.setMinimumHeight(dp(c, 52));
            r.setPadding(dp(c, 10), dp(c, 6), dp(c, 10), dp(c, 6));
            GradientDrawable g = SahlUI.rounded(SahlUI.SURFACE_HIGH,
                    16, c);
            r.setBackground(new RippleDrawable(
                    android.content.res.ColorStateList
                            .valueOf(0x22000000), g, null));
            r.addView(icon(c, text(item.get("أيقونة")), 22,
                    SahlUI.ACCENT));
            TextView t = label(c, text(item.get("عنوان")), 14.5f,
                    SahlUI.TEXT, false);
            t.setPadding(dp(c, 10), 0, 0, 0);
            r.addView(t, weight());
            LinearLayout.LayoutParams rp = new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT);
            rp.topMargin = dp(c, 6);
            list.addView(r, rp);
            final int index = i;
            r.setContentDescription(text(item.get("عنوان")));
            r.setOnClickListener(v -> pressGlassSheet(box, (long) index));
        }
        head.setOnClickListener(v -> {
            if (Boolean.TRUE.equals(m.get("open")))
                closeGlassSheet(box);
            else openGlassSheet(box);
        });
        return box;
    }
    private static void applySheet(Map<String, Object> m) {
        View list = (View) m.get("__list");
        View chevron = (View) m.get("__chevron");
        boolean open = Boolean.TRUE.equals(m.get("open"));
        if (list != null) {
            list.setVisibility(open ? View.VISIBLE : View.GONE);
            if (open && !SahlUI.reducedMotion(list.getContext())) {
                list.setAlpha(0f);
                list.setTranslationY(dp(list.getContext(), 10));
                list.animate().alpha(1f).translationY(0)
                        .setDuration(220).start();
            }
        }
        if (chevron != null)
            chevron.animate().rotation(open ? 180f : 0f)
                    .setDuration(SahlUI.reducedMotion(
                            chevron.getContext()) ? 0 : 200).start();
    }
    public static Object glassSheetValue(Object v) {
        return handle(v, "ورقة_سفلية_زجاجية",
                "قيمة_ورقة_سفلية").get("value");
    }
    public static Object pressGlassSheet(Object v, Object value) {
        Map<String, Object> m = handle(v, "ورقة_سفلية_زجاجية",
                "اضغط_ورقة_سفلية");
        @SuppressWarnings("unchecked")
        List<Map<String, Object>> items =
                (List<Map<String, Object>>) m.get("items");
        int index = indexOf(items, value, "اختيار ورقة سفلية");
        String title = text(items.get(index).get("عنوان"));
        m.put("value", title);
        m.put("open", Boolean.FALSE);
        applySheet(m);
        fire(m, title);
        return title;
    }
    public static Object openGlassSheet(Object v) {
        Map<String, Object> m = handle(v, "ورقة_سفلية_زجاجية",
                "افتح_ورقة_سفلية");
        m.put("open", Boolean.TRUE);
        applySheet(m);
        return Boolean.TRUE;
    }
    public static Object closeGlassSheet(Object v) {
        Map<String, Object> m = handle(v, "ورقة_سفلية_زجاجية",
                "اغلق_ورقة_سفلية");
        m.put("open", Boolean.FALSE);
        applySheet(m);
        return Boolean.FALSE;
    }
    public static Object glassSheetState(Object v) {
        return handle(v, "ورقة_سفلية_زجاجية",
                "حالة_ورقة_سفلية").get("open");
    }

    // ---------------- شريط بحث زجاجي ----------------
    public static View glassSearchBar(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        Object[] args = splitCb(a, cb);
        arity(args, 0, 2, "شريط_بحث_زجاجي");
        String hint = args.length > 0 ? text(args[0]) : "ابحث";
        String initial = args.length > 1 ? text(args[1]) : "";
        Context c = parent.getContext();
        LinearLayout bar = row(c);
        bar.setPadding(dp(c, 14), dp(c, 4), dp(c, 8), dp(c, 4));
        bar.setMinimumHeight(dp(c, 56));
        bar.setBackground(glassBg(c, 999));
        SahlUI.softShadow(bar, SahlUI.ELEVATION);
        parent.addView(bar, SahlUI.lp(parent, 10));
        SahlUI.enter(bar, parent.getChildCount());
        Map<String, Object> m = state(bar);
        m.put("__ui39", "شريط_بحث_زجاجي");
        m.put("value", initial);
        m.put("__cb", cb[0]);
        bar.addView(icon(c, "search", 22, SahlUI.ACCENT));
        EditText input = new EditText(c);
        input.setHint(hint);
        input.setText(initial);
        input.setSingleLine(true);
        input.setTextSize(15f * SahlUI.FONT_SCALE);
        input.setTextColor(SahlUI.TEXT);
        input.setHintTextColor(SahlUI.TEXT_DIM);
        input.setTypeface(SahlUI.font(false));
        input.setBackground(null);
        input.setPadding(dp(c, 10), dp(c, 10), dp(c, 6), dp(c, 10));
        input.setContentDescription(hint);
        bar.addView(input, weight());
        TextView clear = pill(c, "مسح", false);
        clear.setMinHeight(dp(c, 40));
        clear.setVisibility(initial.isEmpty()
                ? View.GONE : View.VISIBLE);
        bar.addView(clear);
        m.put("__input", input);
        m.put("__clear", clear);
        clear.setOnClickListener(v -> clearGlassSearch(bar));
        input.addTextChangedListener(new TextWatcher() {
            public void beforeTextChanged(CharSequence s, int st,
                                          int n, int after) {}
            public void onTextChanged(CharSequence s, int st,
                                      int before, int n) {}
            public void afterTextChanged(Editable s) {
                if (Boolean.TRUE.equals(m.get("__guard"))) return;
                String value = s.toString();
                clear.setVisibility(value.isEmpty()
                        ? View.GONE : View.VISIBLE);
                setValue(m, "value", value);
            }
        });
        return bar;
    }
    private static void applySearch(Map<String, Object> m) {
        EditText input = (EditText) m.get("__input");
        TextView clear = (TextView) m.get("__clear");
        String value = text(m.get("value"));
        if (input != null && !value.equals(input.getText().toString())) {
            m.put("__guard", Boolean.TRUE);
            input.setText(value);
            input.setSelection(value.length());
            m.put("__guard", Boolean.FALSE);
        }
        if (clear != null)
            clear.setVisibility(value.isEmpty()
                    ? View.GONE : View.VISIBLE);
    }
    public static Object glassSearchValue(Object v) {
        return handle(v, "شريط_بحث_زجاجي",
                "قيمة_بحث_زجاجي").get("value");
    }
    public static Object setGlassSearch(Object v, Object value) {
        Map<String, Object> m = handle(v, "شريط_بحث_زجاجي",
                "عين_بحث_زجاجي");
        setValue(m, "value", text(value));
        applySearch(m);
        return m.get("value");
    }
    public static Object clearGlassSearch(Object v) {
        Map<String, Object> m = handle(v, "شريط_بحث_زجاجي",
                "امسح_بحث_زجاجي");
        setValue(m, "value", "");
        applySearch(m);
        return "";
    }

    // ---------------- مؤشر صفحة زجاجي ----------------
    public static View glassPageIndicator(ViewGroup parent,
                                          Object... a) {
        Object[] cb = new Object[1];
        Object[] args = splitCb(a, cb);
        arity(args, 1, 2, "مؤشر_صفحة_زجاجي");
        int count = (int) num(args[0]);
        if (count < 1 || count > 20)
            throw new RuntimeException(
                    "مؤشر_صفحة_زجاجي عدد الصفحات من 1 لـ20");
        int current = args.length > 1
                ? (int) (long) (Long) wrapIndex(args[1], (long) count)
                : 0;
        Context c = parent.getContext();
        LinearLayout bar = row(c);
        bar.setGravity(Gravity.CENTER);
        bar.setPadding(dp(c, 14), dp(c, 10), dp(c, 14), dp(c, 10));
        bar.setBackground(glassBg(c, 999));
        SahlUI.softShadow(bar, SahlUI.ELEVATION_LOW);
        parent.addView(bar, SahlUI.lp(parent, 10));
        SahlUI.enter(bar, parent.getChildCount());
        Map<String, Object> m = state(bar);
        m.put("__ui39", "مؤشر_صفحة_زجاجي");
        m.put("count", (long) count);
        m.put("value", (long) current);
        m.put("__cb", cb[0]);
        List<View> dots = new ArrayList<>();
        m.put("__dots", dots);
        for (int i = 0; i < count; i++) {
            View dot = new View(c);
            LinearLayout.LayoutParams dpLp =
                    new LinearLayout.LayoutParams(dp(c, 8), dp(c, 8));
            dpLp.setMarginStart(dp(c, 3));
            dpLp.setMarginEnd(dp(c, 3));
            dot.setLayoutParams(dpLp);
            dot.setMinimumHeight(dp(c, 8));
            final int index = i;
            dot.setContentDescription("صفحة " + (i + 1));
            dot.setOnClickListener(
                    v -> setPageIndicator(bar, (long) index));
            dots.add(dot);
            bar.addView(dot);
        }
        applyIndicator(m);
        return bar;
    }
    private static void applyIndicator(Map<String, Object> m) {
        @SuppressWarnings("unchecked")
        List<View> dots = (List<View>) m.get("__dots");
        if (dots == null) return;
        int current = (int) num(m.get("value"));
        for (int i = 0; i < dots.size(); i++) {
            View dot = dots.get(i);
            Context c = dot.getContext();
            boolean active = i == current;
            LinearLayout.LayoutParams lp =
                    (LinearLayout.LayoutParams) dot.getLayoutParams();
            lp.width = dp(c, active ? 24 : 8);
            dot.setLayoutParams(lp);
            dot.setBackground(SahlUI.rounded(
                    active ? SahlUI.ACCENT : SahlUI.OUTLINE, 999, c));
            dot.setAlpha(active ? 1f : 0.7f);
        }
    }
    public static Object pageIndicatorValue(Object v) {
        return handle(v, "مؤشر_صفحة_زجاجي",
                "قيمة_مؤشر_صفحة").get("value");
    }
    public static Object setPageIndicator(Object v, Object value) {
        Map<String, Object> m = handle(v, "مؤشر_صفحة_زجاجي",
                "عين_مؤشر_صفحة");
        setValue(m, "value", wrapIndex(value, m.get("count")));
        applyIndicator(m);
        return m.get("value");
    }
    public static Object nextPageIndicator(Object v) {
        Map<String, Object> m = handle(v, "مؤشر_صفحة_زجاجي",
                "التالي_مؤشر_صفحة");
        return setPageIndicator(v, (long) num(m.get("value")) + 1);
    }
    public static Object prevPageIndicator(Object v) {
        Map<String, Object> m = handle(v, "مؤشر_صفحة_زجاجي",
                "السابق_مؤشر_صفحة");
        return setPageIndicator(v, (long) num(m.get("value")) - 1);
    }

    // ---------------- بطاقة سحب للحذف ----------------
    public static View swipeDeleteCard(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        Object[] args = splitCb(a, cb);
        arity(args, 1, 2, "بطاقة_سحب_للحذف");
        Context c = parent.getContext();
        FrameLayout frame = new FrameLayout(c);
        parent.addView(frame, SahlUI.lp(parent, 10));
        SahlUI.enter(frame, parent.getChildCount());
        Map<String, Object> m = state(frame);
        m.put("__ui39", "بطاقة_سحب_للحذف");
        m.put("value", "ظاهرة");
        m.put("__cb", cb[0]);
        LinearLayout deleteBg = row(c);
        deleteBg.setGravity(Gravity.CENTER_VERTICAL | Gravity.END);
        deleteBg.setPadding(dp(c, 16), dp(c, 14), dp(c, 20), dp(c, 14));
        deleteBg.setBackground(bg(c, 0xFFB3543F, SahlUI.RADIUS));
        TextView deleteText = label(c, "حذف", 14.5f, 0xFFFFFFFF, true);
        deleteText.setPadding(dp(c, 6), 0, 0, 0);
        deleteBg.addView(icon(c, "delete", 22, 0xFFFFFFFF));
        deleteBg.addView(deleteText);
        frame.addView(deleteBg, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT));
        LinearLayout face = new LinearLayout(c);
        face.setOrientation(LinearLayout.VERTICAL);
        face.setPadding(dp(c, 16), dp(c, 14), dp(c, 16), dp(c, 16));
        face.setBackground(bg(c, SahlUI.SURFACE, SahlUI.RADIUS));
        SahlUI.softShadow(face, SahlUI.ELEVATION);
        face.addView(label(c, text(args[0]), 15.5f, SahlUI.TEXT, true));
        if (args.length > 1 && !text(args[1]).isEmpty()) {
            TextView body = label(c, text(args[1]), 13.5f,
                    SahlUI.TEXT_DIM, false);
            body.setPadding(0, dp(c, 4), 0, 0);
            face.addView(body);
        }
        TextView hint = label(c, "اسحب شمال للحذف", 11.5f,
                SahlUI.ACCENT, true);
        hint.setPadding(0, dp(c, 8), 0, 0);
        face.addView(hint);
        frame.addView(face, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT));
        LinearLayout undo = row(c);
        undo.setPadding(dp(c, 16), dp(c, 10), dp(c, 10), dp(c, 10));
        undo.setBackground(glassBg(c, SahlUI.RADIUS));
        TextView undoText = label(c, "اتحذفت البطاقة", 13.5f,
                SahlUI.TEXT, false);
        undo.addView(undoText, weight());
        TextView restore = pill(c, "استعادة", true);
        restore.setMinHeight(dp(c, 40));
        undo.addView(restore);
        undo.setVisibility(View.GONE);
        frame.addView(undo, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT));
        m.put("__face", face);
        m.put("__undo", undo);
        m.put("__delete_bg", deleteBg);
        restore.setOnClickListener(v -> restoreSwipeCard(frame));
        final float[] downX = {0f};
        face.setOnTouchListener((v, event) -> {
            if ("محذوفة".equals(m.get("value"))) return false;
            switch (event.getActionMasked()) {
                case MotionEvent.ACTION_DOWN:
                    downX[0] = event.getRawX();
                    return true;
                case MotionEvent.ACTION_MOVE: {
                    float dx = event.getRawX() - downX[0];
                    float min = -v.getWidth() * 0.45f;
                    v.setTranslationX(Math.max(min, Math.min(0, dx)));
                    return true;
                }
                case MotionEvent.ACTION_UP:
                case MotionEvent.ACTION_CANCEL: {
                    boolean past = v.getTranslationX()
                            < -v.getWidth() * 0.32f;
                    if (past) deleteSwipeCard(frame);
                    else v.animate().translationX(0)
                            .setDuration(SahlUI.reducedMotion(c)
                                    ? 0 : 180).start();
                    return true;
                }
                default:
                    return false;
            }
        });
        return frame;
    }
    private static void applySwipeDelete(Map<String, Object> m) {
        View face = (View) m.get("__face");
        View undo = (View) m.get("__undo");
        View deleteBg = (View) m.get("__delete_bg");
        boolean deleted = "محذوفة".equals(m.get("value"));
        if (face != null) {
            face.setVisibility(deleted ? View.GONE : View.VISIBLE);
            if (!deleted) face.setTranslationX(0);
        }
        if (deleteBg != null)
            deleteBg.setVisibility(deleted ? View.GONE : View.VISIBLE);
        if (undo != null)
            undo.setVisibility(deleted ? View.VISIBLE : View.GONE);
    }
    public static Object swipeDeleteState(Object v) {
        return handle(v, "بطاقة_سحب_للحذف",
                "حالة_سحب_حذف").get("value");
    }
    public static Object deleteSwipeCard(Object v) {
        Map<String, Object> m = handle(v, "بطاقة_سحب_للحذف",
                "احذف_بطاقة_سحب");
        setValue(m, "value", "محذوفة");
        applySwipeDelete(m);
        return m.get("value");
    }
    public static Object restoreSwipeCard(Object v) {
        Map<String, Object> m = handle(v, "بطاقة_سحب_للحذف",
                "استعد_بطاقة_سحب");
        setValue(m, "value", "ظاهرة");
        applySwipeDelete(m);
        return m.get("value");
    }

    // ---------------- شريط تقدم متموج ----------------
    private static final class WavyView extends View {
        double pct;
        float phase;
        ValueAnimator animator;
        WavyView(Context c) {
            super(c);
            setMinimumHeight(dp(c, 26));
        }
        @Override protected void onAttachedToWindow() {
            super.onAttachedToWindow();
            if (!SahlUI.reducedMotion(getContext()) && animator == null) {
                animator = ValueAnimator.ofFloat(0f, (float) (Math.PI * 2));
                animator.setDuration(1600);
                animator.setRepeatCount(ValueAnimator.INFINITE);
                animator.setInterpolator(new LinearInterpolator());
                animator.addUpdateListener(an -> {
                    phase = (float) an.getAnimatedValue();
                    invalidate();
                });
                animator.start();
            }
        }
        @Override protected void onDetachedFromWindow() {
            if (animator != null) { animator.cancel(); animator = null; }
            super.onDetachedFromWindow();
        }
        @Override protected void onDraw(Canvas canvas) {
            super.onDraw(canvas);
            float w = getWidth(), h = getHeight();
            Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
            paint.setColor(SahlUI.SURFACE_HIGH);
            canvas.drawRoundRect(new RectF(0, h * 0.25f, w, h * 0.75f),
                    h / 2, h / 2, paint);
            float fillW = (float) (w * Math.max(0, Math.min(1, pct)));
            if (fillW <= 0) return;
            Path wave = new Path();
            float midY = h / 2f, amp = h * 0.16f;
            wave.moveTo(0, midY);
            for (float x = 0; x <= fillW; x += 4) {
                float y = midY + (float) Math.sin(
                        x / Math.max(1f, dp(getContext(), 14)) + phase)
                        * amp;
                wave.lineTo(x, y);
            }
            wave.lineTo(fillW, h * 0.78f);
            wave.lineTo(0, h * 0.78f);
            wave.close();
            paint.setColor(SahlUI.ACCENT);
            canvas.save();
            Path clip = new Path();
            clip.addRoundRect(new RectF(0, h * 0.22f, w, h * 0.78f),
                    h / 2, h / 2, Path.Direction.CW);
            canvas.clipPath(clip);
            canvas.drawPath(wave, paint);
            canvas.restore();
        }
    }
    public static View wavyProgress(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        Object[] args = splitCb(a, cb);
        arity(args, 2, 3, "شريط_تقدم_متموج");
        double hi = args.length > 2 ? num(args[2]) : 100;
        if (hi <= 0)
            throw new RuntimeException(
                    "شريط_تقدم_متموج الأقصى لازم يكون موجباً");
        double value = Math.max(0, Math.min(hi, num(args[1])));
        Context c = parent.getContext();
        LinearLayout box = card(parent, false);
        Map<String, Object> m = state(box);
        m.put("__ui39", "شريط_تقدم_متموج");
        m.put("value", norm(value));
        m.put("max", norm(hi));
        m.put("__cb", cb[0]);
        LinearLayout head = row(c);
        head.addView(label(c, text(args[0]), 14.5f, SahlUI.TEXT, true),
                weight());
        TextView valueText = label(c, "", 14.5f, SahlUI.ACCENT, true);
        head.addView(valueText);
        box.addView(head);
        WavyView wave = new WavyView(c);
        LinearLayout.LayoutParams wp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(c, 26));
        wp.topMargin = dp(c, 8);
        box.addView(wave, wp);
        m.put("__wave", wave);
        m.put("__value_text", valueText);
        applyWavy(m);
        return box;
    }
    private static void applyWavy(Map<String, Object> m) {
        WavyView wave = (WavyView) m.get("__wave");
        TextView valueText = (TextView) m.get("__value_text");
        double value = num(m.get("value")), hi = num(m.get("max"));
        if (wave != null) {
            wave.pct = hi == 0 ? 0 : value / hi;
            wave.invalidate();
        }
        if (valueText != null)
            valueText.setText(text(norm(value)) + "/"
                    + text(norm(hi)));
    }
    public static Object wavyProgressValue(Object v) {
        return handle(v, "شريط_تقدم_متموج",
                "قيمة_تقدم_متموج").get("value");
    }
    public static Object setWavyProgress(Object v, Object value) {
        Map<String, Object> m = handle(v, "شريط_تقدم_متموج",
                "عين_تقدم_متموج");
        double clamped = Math.max(0,
                Math.min(num(m.get("max")), num(value)));
        setValue(m, "value", norm(clamped));
        applyWavy(m);
        return m.get("value");
    }

    // ---------------- مقياس حرارة ----------------
    private static final class ThermoView extends View {
        double pct;
        int fillColor = SahlUI.ACCENT;
        ThermoView(Context c) {
            super(c);
            setMinimumWidth(dp(c, 44));
            setMinimumHeight(dp(c, 150));
        }
        @Override protected void onDraw(Canvas canvas) {
            super.onDraw(canvas);
            float w = getWidth(), h = getHeight();
            float tubeW = dp(getContext(), 16);
            float cx = w / 2f;
            float bulbR = dp(getContext(), 17);
            float top = dp(getContext(), 8);
            float bottom = h - bulbR * 1.4f;
            Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
            paint.setColor(SahlUI.SURFACE_HIGH);
            canvas.drawRoundRect(new RectF(cx - tubeW / 2, top,
                    cx + tubeW / 2, bottom + bulbR * 0.5f),
                    tubeW / 2, tubeW / 2, paint);
            canvas.drawCircle(cx, h - bulbR, bulbR, paint);
            float fillTop = (float) (bottom
                    - (bottom - top) * Math.max(0, Math.min(1, pct)));
            paint.setColor(fillColor);
            float inner = tubeW * 0.55f;
            canvas.drawRoundRect(new RectF(cx - inner / 2, fillTop,
                    cx + inner / 2, bottom + bulbR * 0.4f),
                    inner / 2, inner / 2, paint);
            canvas.drawCircle(cx, h - bulbR, bulbR * 0.72f, paint);
            paint.setColor(SahlUI.OUTLINE);
            for (int i = 0; i <= 4; i++) {
                float y = top + (bottom - top) * i / 4f;
                canvas.drawRect(cx + tubeW / 2 + dp(getContext(), 3),
                        y, cx + tubeW / 2 + dp(getContext(), 10),
                        y + dp(getContext(), 2), paint);
            }
        }
    }
    public static View thermometerGauge(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        Object[] args = splitCb(a, cb);
        arity(args, 4, 5, "مقياس_حرارة");
        double lo = num(args[2]), hi = num(args[3]);
        if (lo >= hi)
            throw new RuntimeException(
                    "مقياس_حرارة الحد الأدنى لازم يكون أصغر من الأقصى");
        double value = Math.max(lo, Math.min(hi, num(args[1])));
        String unit = args.length > 4 ? text(args[4]) : "°";
        Context c = parent.getContext();
        LinearLayout box = card(parent, false);
        Map<String, Object> m = state(box);
        m.put("__ui39", "مقياس_حرارة");
        m.put("value", norm(value));
        m.put("min", norm(lo));
        m.put("max", norm(hi));
        m.put("unit", unit);
        m.put("__cb", cb[0]);
        LinearLayout body = row(c);
        ThermoView thermo = new ThermoView(c);
        body.addView(thermo, new LinearLayout.LayoutParams(
                dp(c, 52), dp(c, 160)));
        LinearLayout texts = new LinearLayout(c);
        texts.setOrientation(LinearLayout.VERTICAL);
        texts.setPadding(dp(c, 12), 0, 0, 0);
        texts.addView(label(c, text(args[0]), 15, SahlUI.TEXT, true));
        TextView valueText = label(c, "", 26, SahlUI.ACCENT, true);
        valueText.setPadding(0, dp(c, 6), 0, 0);
        texts.addView(valueText);
        texts.addView(label(c,
                text(norm(lo)) + unit + " .. " + text(norm(hi)) + unit,
                12.5f, SahlUI.TEXT_DIM, false));
        body.addView(texts, weight());
        box.addView(body);
        m.put("__thermo", thermo);
        m.put("__value_text", valueText);
        applyThermo(m);
        return box;
    }
    private static void applyThermo(Map<String, Object> m) {
        ThermoView thermo = (ThermoView) m.get("__thermo");
        TextView valueText = (TextView) m.get("__value_text");
        double value = num(m.get("value")), lo = num(m.get("min")),
                hi = num(m.get("max"));
        String hex = text(heatColor(value, lo, hi));
        if (thermo != null) {
            thermo.pct = hi == lo ? 0 : (value - lo) / (hi - lo);
            try { thermo.fillColor = Color.parseColor(hex); }
            catch (IllegalArgumentException ignored) {}
            thermo.invalidate();
        }
        if (valueText != null) {
            valueText.setText(text(norm(value)) + text(m.get("unit")));
            try { valueText.setTextColor(Color.parseColor(hex)); }
            catch (IllegalArgumentException ignored) {}
        }
    }
    public static Object thermometerValue(Object v) {
        return handle(v, "مقياس_حرارة", "قيمة_حرارة").get("value");
    }
    public static Object setThermometer(Object v, Object value) {
        Map<String, Object> m = handle(v, "مقياس_حرارة", "عين_حرارة");
        double clamped = Math.max(num(m.get("min")),
                Math.min(num(m.get("max")), num(value)));
        setValue(m, "value", norm(clamped));
        applyThermo(m);
        return m.get("value");
    }

    // ---------------- رقائق أيقونات ----------------
    public static View iconChips(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        Object[] args = splitCb(a, cb);
        arity(args, 1, 2, "رقائق_أيقونات");
        List<Map<String, Object>> chips = validateItems(args[0], 2, 10,
                "رقائق_أيقونات بتاخد قائمة من رقاقتين لـ10",
                false, false);
        int current = args.length > 1
                ? indexOf(chips, args[1], "رقاقة أيقونة") : 0;
        Context c = parent.getContext();
        HorizontalScrollView scroll = new HorizontalScrollView(c);
        scroll.setHorizontalScrollBarEnabled(false);
        parent.addView(scroll, SahlUI.lp(parent, 10));
        SahlUI.enter(scroll, parent.getChildCount());
        Map<String, Object> m = state(scroll);
        m.put("__ui39", "رقائق_أيقونات");
        m.put("items", chips);
        m.put("value", (long) current);
        m.put("__cb", cb[0]);
        LinearLayout strip = row(c);
        strip.setPadding(dp(c, 2), dp(c, 4), dp(c, 2), dp(c, 4));
        scroll.addView(strip);
        List<View> cells = new ArrayList<>();
        List<TextView> titles = new ArrayList<>();
        m.put("__cells", cells);
        m.put("__titles", titles);
        for (int i = 0; i < chips.size(); i++) {
            Map<String, Object> chip = chips.get(i);
            LinearLayout cell = row(c);
            cell.setMinimumHeight(dp(c, 48));
            cell.setPadding(dp(c, 14), dp(c, 8), dp(c, 14), dp(c, 8));
            cell.addView(icon(c, text(chip.get("أيقونة")), 20,
                    SahlUI.ACCENT));
            TextView t = label(c, text(chip.get("عنوان")), 13.5f,
                    SahlUI.TEXT, true);
            t.setPadding(dp(c, 7), 0, 0, 0);
            cell.addView(t);
            LinearLayout.LayoutParams cp =
                    new LinearLayout.LayoutParams(
                            ViewGroup.LayoutParams.WRAP_CONTENT,
                            ViewGroup.LayoutParams.WRAP_CONTENT);
            cp.setMarginEnd(dp(c, 8));
            strip.addView(cell, cp);
            cells.add(cell);
            titles.add(t);
            final int index = i;
            cell.setContentDescription(text(chip.get("عنوان")));
            cell.setOnClickListener(
                    v -> pressIconChip(scroll, (long) index));
        }
        applyChips(m);
        return scroll;
    }
    private static void applyChips(Map<String, Object> m) {
        @SuppressWarnings("unchecked")
        List<View> cells = (List<View>) m.get("__cells");
        @SuppressWarnings("unchecked")
        List<TextView> titles = (List<TextView>) m.get("__titles");
        if (cells == null) return;
        int current = (int) num(m.get("value"));
        for (int i = 0; i < cells.size(); i++) {
            boolean active = i == current;
            Context c = cells.get(i).getContext();
            GradientDrawable g = SahlUI.rounded(
                    active ? SahlUI.ACCENT_SOFT : SahlUI.SURFACE, 999, c);
            g.setStroke(dp(c, 1),
                    active ? SahlUI.ACCENT : SahlUI.OUTLINE);
            cells.get(i).setBackground(new RippleDrawable(
                    android.content.res.ColorStateList
                            .valueOf(0x22000000), g, null));
            if (titles != null && i < titles.size())
                titles.get(i).setTextColor(
                        active ? SahlUI.ACCENT : SahlUI.TEXT_DIM);
        }
    }
    public static Object iconChipsValue(Object v) {
        return handle(v, "رقائق_أيقونات",
                "قيمة_رقائق_أيقونات").get("value");
    }
    public static Object setIconChips(Object v, Object value) {
        Map<String, Object> m = handle(v, "رقائق_أيقونات",
                "عين_رقائق_أيقونات");
        @SuppressWarnings("unchecked")
        List<Map<String, Object>> items =
                (List<Map<String, Object>>) m.get("items");
        setValue(m, "value",
                (long) indexOf(items, value, "رقاقة أيقونة"));
        applyChips(m);
        return m.get("value");
    }
    public static Object pressIconChip(Object v, Object value) {
        Map<String, Object> m = handle(v, "رقائق_أيقونات",
                "اضغط_رقاقة_أيقونة");
        @SuppressWarnings("unchecked")
        List<Map<String, Object>> items =
                (List<Map<String, Object>>) m.get("items");
        int index = indexOf(items, value, "رقاقة أيقونة");
        m.put("value", (long) index);
        applyChips(m);
        fire(m, (long) index);
        return (long) index;
    }

    // ---------------- قائمة أفقية بطاقات ----------------
    public static View horizontalCardRail(ViewGroup parent,
                                          Object... a) {
        Object[] cb = new Object[1];
        Object[] args = splitCb(a, cb);
        arity(args, 1, 1, "قائمة_أفقية_بطاقات");
        List<Map<String, Object>> cards = validateItems(args[0], 1, 20,
                "قائمة_أفقية_بطاقات بتاخد قائمة من بطاقة لـ20 بطاقة",
                true, false);
        Context c = parent.getContext();
        HorizontalScrollView scroll = new HorizontalScrollView(c);
        scroll.setHorizontalScrollBarEnabled(false);
        parent.addView(scroll, SahlUI.lp(parent, 10));
        SahlUI.enter(scroll, parent.getChildCount());
        Map<String, Object> m = state(scroll);
        m.put("__ui39", "قائمة_أفقية_بطاقات");
        m.put("items", cards);
        m.put("value", -1L);
        m.put("__cb", cb[0]);
        m.put("__scroll", scroll);
        LinearLayout strip = row(c);
        strip.setGravity(Gravity.TOP);
        strip.setPadding(dp(c, 2), dp(c, 4), dp(c, 2), dp(c, 6));
        scroll.addView(strip);
        List<View> cells = new ArrayList<>();
        m.put("__cells", cells);
        for (int i = 0; i < cards.size(); i++) {
            Map<String, Object> cardItem = cards.get(i);
            LinearLayout cell = new LinearLayout(c);
            cell.setOrientation(LinearLayout.VERTICAL);
            cell.setPadding(dp(c, 14), dp(c, 14), dp(c, 14), dp(c, 14));
            cell.setMinimumHeight(dp(c, 128));
            FrameLayout iconBadge = new FrameLayout(c);
            iconBadge.setBackground(SahlUI.rounded(
                    SahlUI.ACCENT_SOFT, 14, c));
            View ic = icon(c, text(cardItem.get("أيقونة")), 24,
                    SahlUI.ACCENT);
            FrameLayout.LayoutParams ip = new FrameLayout.LayoutParams(
                    dp(c, 24), dp(c, 24), Gravity.CENTER);
            iconBadge.addView(ic, ip);
            cell.addView(iconBadge, new LinearLayout.LayoutParams(
                    dp(c, 44), dp(c, 44)));
            TextView t = label(c, text(cardItem.get("عنوان")), 14.5f,
                    SahlUI.TEXT, true);
            t.setPadding(0, dp(c, 10), 0, 0);
            cell.addView(t);
            if (!text(cardItem.get("نص")).isEmpty()) {
                TextView b = label(c, text(cardItem.get("نص")), 12.5f,
                        SahlUI.TEXT_DIM, false);
                b.setPadding(0, dp(c, 3), 0, 0);
                cell.addView(b);
            }
            LinearLayout.LayoutParams cp =
                    new LinearLayout.LayoutParams(dp(c, 156),
                            ViewGroup.LayoutParams.WRAP_CONTENT);
            cp.setMarginEnd(dp(c, 10));
            strip.addView(cell, cp);
            cells.add(cell);
            final int index = i;
            cell.setContentDescription(text(cardItem.get("عنوان")));
            cell.setOnClickListener(
                    v -> pressRailCard(scroll, (long) index));
        }
        applyRail(m);
        return scroll;
    }
    private static void applyRail(Map<String, Object> m) {
        @SuppressWarnings("unchecked")
        List<View> cells = (List<View>) m.get("__cells");
        if (cells == null) return;
        int current = (int) num(m.get("value"));
        for (int i = 0; i < cells.size(); i++) {
            Context c = cells.get(i).getContext();
            GradientDrawable g = SahlUI.rounded(SahlUI.SURFACE,
                    SahlUI.RADIUS, c);
            g.setStroke(dp(c, i == current ? 2 : 1),
                    i == current ? SahlUI.ACCENT : SahlUI.OUTLINE);
            cells.get(i).setBackground(new RippleDrawable(
                    android.content.res.ColorStateList
                            .valueOf(0x22000000), g, null));
            SahlUI.softShadow(cells.get(i), SahlUI.ELEVATION_LOW);
        }
    }
    public static Object cardRailValue(Object v) {
        return handle(v, "قائمة_أفقية_بطاقات",
                "قيمة_قائمة_أفقية").get("value");
    }
    public static Object pressRailCard(Object v, Object value) {
        Map<String, Object> m = handle(v, "قائمة_أفقية_بطاقات",
                "اضغط_بطاقة_أفقية");
        @SuppressWarnings("unchecked")
        List<Map<String, Object>> items =
                (List<Map<String, Object>>) m.get("items");
        int index = indexOf(items, value, "بطاقة أفقية");
        m.put("value", (long) index);
        applyRail(m);
        fire(m, (long) index);
        return (long) index;
    }
    public static Object scrollCardRail(Object v, Object value) {
        Map<String, Object> m = handle(v, "قائمة_أفقية_بطاقات",
                "مرر_لقائمة_أفقية");
        @SuppressWarnings("unchecked")
        List<Map<String, Object>> items =
                (List<Map<String, Object>>) m.get("items");
        int index = indexOf(items, value, "بطاقة أفقية");
        setValue(m, "value", (long) index);
        applyRail(m);
        HorizontalScrollView scroll =
                (HorizontalScrollView) m.get("__scroll");
        @SuppressWarnings("unchecked")
        List<View> cells = (List<View>) m.get("__cells");
        if (scroll != null && cells != null && index < cells.size()) {
            View cell = cells.get(index);
            scroll.post(() -> scroll.smoothScrollTo(
                    Math.max(0, cell.getLeft()
                            - dp(scroll.getContext(), 8)), 0));
        }
        return (long) index;
    }

    // ---------------- مبدل أيقونة ----------------
    public static View iconToggle(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        Object[] args = splitCb(a, cb);
        arity(args, 2, 4, "مبدل_أيقونة");
        Context c = parent.getContext();
        LinearLayout box = card(parent, false);
        Map<String, Object> m = state(box);
        m.put("__ui39", "مبدل_أيقونة");
        m.put("icon_on", text(args[1]));
        m.put("icon_off", args.length > 2
                ? text(args[2]) : text(args[1]));
        m.put("value", args.length > 3
                ? truthy(args[3]) : Boolean.FALSE);
        m.put("__cb", cb[0]);
        LinearLayout body = row(c);
        body.addView(label(c, text(args[0]), 15, SahlUI.TEXT, true),
                weight());
        FrameLayout button = new FrameLayout(c);
        button.setMinimumWidth(dp(c, 52));
        button.setMinimumHeight(dp(c, 52));
        body.addView(button, new LinearLayout.LayoutParams(
                dp(c, 52), dp(c, 52)));
        box.addView(body);
        m.put("__button", button);
        button.setContentDescription(text(args[0]));
        button.setOnClickListener(v -> toggleIconToggle(box));
        applyToggle(m);
        return box;
    }
    private static void applyToggle(Map<String, Object> m) {
        FrameLayout button = (FrameLayout) m.get("__button");
        if (button == null) return;
        Context c = button.getContext();
        boolean on = Boolean.TRUE.equals(m.get("value"));
        GradientDrawable g = SahlUI.rounded(
                on ? SahlUI.ACCENT_SOFT : SahlUI.SURFACE_HIGH, 999, c);
        g.setStroke(dp(c, 1), on ? SahlUI.ACCENT : SahlUI.OUTLINE);
        button.setBackground(new RippleDrawable(
                android.content.res.ColorStateList.valueOf(0x22000000),
                g, null));
        button.removeAllViews();
        View ic = icon(c, text(m.get(on ? "icon_on" : "icon_off")), 26,
                on ? SahlUI.ACCENT : SahlUI.TEXT_DIM);
        button.addView(ic, new FrameLayout.LayoutParams(
                dp(c, 26), dp(c, 26), Gravity.CENTER));
        if (!SahlUI.reducedMotion(c)) {
            ic.setScaleX(0.7f);
            ic.setScaleY(0.7f);
            ic.animate().scaleX(1f).scaleY(1f)
                    .setDuration(180).start();
        }
    }
    public static Object iconToggleValue(Object v) {
        return handle(v, "مبدل_أيقونة",
                "قيمة_مبدل_أيقونة").get("value");
    }
    public static Object setIconToggle(Object v, Object value) {
        Map<String, Object> m = handle(v, "مبدل_أيقونة",
                "عين_مبدل_أيقونة");
        setValue(m, "value", truthy(value));
        applyToggle(m);
        return m.get("value");
    }
    public static Object toggleIconToggle(Object v) {
        Map<String, Object> m = handle(v, "مبدل_أيقونة",
                "بدل_مبدل_أيقونة");
        boolean next = !Boolean.TRUE.equals(m.get("value"));
        m.put("value", next);
        applyToggle(m);
        fire(m, next);
        return next;
    }

    // ---------------- زر نبضي ----------------
    private static final class PulseRingView extends View {
        float progress;
        ValueAnimator animator;
        PulseRingView(Context c) { super(c); }
        @Override protected void onAttachedToWindow() {
            super.onAttachedToWindow();
            if (!SahlUI.reducedMotion(getContext()) && animator == null) {
                animator = ValueAnimator.ofFloat(0f, 1f);
                animator.setDuration(1500);
                animator.setRepeatCount(ValueAnimator.INFINITE);
                animator.setInterpolator(new LinearInterpolator());
                animator.addUpdateListener(an -> {
                    progress = (float) an.getAnimatedValue();
                    invalidate();
                });
                animator.start();
            }
        }
        @Override protected void onDetachedFromWindow() {
            if (animator != null) { animator.cancel(); animator = null; }
            super.onDetachedFromWindow();
        }
        @Override protected void onDraw(Canvas canvas) {
            super.onDraw(canvas);
            float w = getWidth(), h = getHeight();
            float inset = dp(getContext(), 3)
                    + progress * dp(getContext(), 9);
            Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
            paint.setStyle(Paint.Style.STROKE);
            paint.setStrokeWidth(dp(getContext(), 2));
            int alpha = (int) (150 * (1f - progress));
            paint.setColor(Color.argb(alpha, Color.red(SahlUI.ACCENT),
                    Color.green(SahlUI.ACCENT),
                    Color.blue(SahlUI.ACCENT)));
            canvas.drawRoundRect(new RectF(inset, inset, w - inset,
                    h - inset), h / 2f, h / 2f, paint);
        }
    }
    public static View pulseButton(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        Object[] args = splitCb(a, cb);
        arity(args, 1, 2, "زر_نبضي");
        String iconName = args.length > 1 ? text(args[1]) : "bolt";
        Context c = parent.getContext();
        FrameLayout frame = new FrameLayout(c);
        frame.setPadding(dp(c, 12), dp(c, 12), dp(c, 12), dp(c, 12));
        parent.addView(frame, SahlUI.lp(parent, 10));
        SahlUI.enter(frame, parent.getChildCount());
        Map<String, Object> m = state(frame);
        m.put("__ui39", "زر_نبضي");
        m.put("value", 0L);
        m.put("__cb", cb[0]);
        PulseRingView ring = new PulseRingView(c);
        frame.addView(ring, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT));
        LinearLayout button = row(c);
        button.setGravity(Gravity.CENTER);
        button.setMinimumHeight(dp(c, 54));
        button.setPadding(dp(c, 20), dp(c, 10), dp(c, 20), dp(c, 10));
        GradientDrawable g = SahlUI.rounded(SahlUI.ACCENT, 999, c);
        button.setBackground(new RippleDrawable(
                android.content.res.ColorStateList.valueOf(0x33FFFFFF),
                g, null));
        SahlUI.softShadow(button, SahlUI.ELEVATION);
        button.addView(icon(c, iconName, 22, SahlUI.ON_ACCENT));
        TextView t = label(c, text(args[0]), 15, SahlUI.ON_ACCENT, true);
        t.setPadding(dp(c, 8), 0, 0, 0);
        button.addView(t);
        frame.addView(button, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT));
        button.setContentDescription(text(args[0]));
        button.setOnClickListener(v -> pressPulseButton(frame));
        return frame;
    }
    public static Object pulseButtonValue(Object v) {
        return handle(v, "زر_نبضي", "قيمة_زر_نبضي").get("value");
    }
    public static Object pressPulseButton(Object v) {
        Map<String, Object> m = handle(v, "زر_نبضي", "اضغط_زر_نبضي");
        long next = (long) num(m.get("value")) + 1;
        m.put("value", next);
        fire(m, next);
        return next;
    }

    // ---------------- تلميح زجاجي ----------------
    public static View glassTooltip(ViewGroup parent, Object... a) {
        arity(a, 2, 2, "تلميح_زجاجي");
        Context c = parent.getContext();
        LinearLayout box = new LinearLayout(c);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setGravity(Gravity.CENTER_HORIZONTAL);
        parent.addView(box, SahlUI.lp(parent, 10));
        SahlUI.enter(box, parent.getChildCount());
        Map<String, Object> m = state(box);
        m.put("__ui39", "تلميح_زجاجي");
        m.put("value", Boolean.FALSE);
        LinearLayout bubble = row(c);
        bubble.setPadding(dp(c, 14), dp(c, 10), dp(c, 14), dp(c, 10));
        bubble.setBackground(glassBg(c, 18));
        SahlUI.softShadow(bubble, SahlUI.ELEVATION_HIGH);
        bubble.addView(icon(c, "info", 18, SahlUI.ACCENT));
        TextView tip = label(c, text(a[1]), 13, SahlUI.TEXT, false);
        tip.setPadding(dp(c, 8), 0, 0, 0);
        bubble.addView(tip);
        bubble.setVisibility(View.GONE);
        LinearLayout.LayoutParams bp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT,
                ViewGroup.LayoutParams.WRAP_CONTENT);
        bp.gravity = Gravity.CENTER_HORIZONTAL;
        bp.bottomMargin = dp(c, 8);
        box.addView(bubble, bp);
        TextView anchor = pill(c, text(a[0]), false);
        LinearLayout.LayoutParams ap = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT,
                ViewGroup.LayoutParams.WRAP_CONTENT);
        ap.gravity = Gravity.CENTER_HORIZONTAL;
        box.addView(anchor, ap);
        m.put("__bubble", bubble);
        anchor.setOnClickListener(v -> {
            if (Boolean.TRUE.equals(m.get("value")))
                hideGlassTooltip(box);
            else showGlassTooltip(box);
        });
        return box;
    }
    private static void applyTooltip(Map<String, Object> m) {
        View bubble = (View) m.get("__bubble");
        if (bubble == null) return;
        boolean show = Boolean.TRUE.equals(m.get("value"));
        bubble.setVisibility(show ? View.VISIBLE : View.GONE);
        if (show && !SahlUI.reducedMotion(bubble.getContext())) {
            bubble.setAlpha(0f);
            bubble.setTranslationY(dp(bubble.getContext(), 6));
            bubble.animate().alpha(1f).translationY(0)
                    .setDuration(200).start();
        }
    }
    public static Object glassTooltipState(Object v) {
        return handle(v, "تلميح_زجاجي", "حالة_تلميح").get("value");
    }
    public static Object showGlassTooltip(Object v) {
        Map<String, Object> m = handle(v, "تلميح_زجاجي",
                "اظهر_تلميح");
        m.put("value", Boolean.TRUE);
        applyTooltip(m);
        return Boolean.TRUE;
    }
    public static Object hideGlassTooltip(Object v) {
        Map<String, Object> m = handle(v, "تلميح_زجاجي",
                "اخف_تلميح");
        m.put("value", Boolean.FALSE);
        applyTooltip(m);
        return Boolean.FALSE;
    }

    // ---------------- منتقي رقم عجلة ----------------
    private static double wheelSnap(Map<String, Object> m, Object v) {
        double lo = num(m.get("min")), hi = num(m.get("max")),
                step = num(m.get("step"));
        double snapped = lo + Math.floor((num(v) - lo) / step + 0.5)
                * step;
        return Math.max(lo, Math.min(hi, snapped));
    }
    public static View wheelNumberPicker(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        Object[] args = splitCb(a, cb);
        arity(args, 3, 5, "منتقي_رقم_عجلة");
        double lo = num(args[1]), hi = num(args[2]);
        if (lo >= hi)
            throw new RuntimeException(
                    "منتقي_رقم_عجلة الحد الأدنى لازم يكون أصغر من الأقصى");
        double step = args.length > 4 ? num(args[4]) : 1;
        if (step <= 0)
            throw new RuntimeException(
                    "منتقي_رقم_عجلة الخطوة لازم تكون موجبة");
        long slots = (long) Math.floor((hi - lo) / step) + 1;
        if (slots > 2000)
            throw new RuntimeException(
                    "منتقي_رقم_عجلة النطاق واسع قوي على العجلة "
                    + "(أكتر من 2000 قيمة) — كبّر الخطوة");
        Context c = parent.getContext();
        LinearLayout box = card(parent, true);
        Map<String, Object> m = state(box);
        m.put("__ui39", "منتقي_رقم_عجلة");
        m.put("min", norm(lo));
        m.put("max", norm(hi));
        m.put("step", norm(step));
        m.put("value", norm(wheelSnap(m,
                args.length > 3 ? args[3] : lo)));
        m.put("__cb", cb[0]);
        LinearLayout head = row(c);
        head.addView(label(c, text(args[0]), 15, SahlUI.TEXT, true),
                weight());
        TextView valueText = label(c, "", 16, SahlUI.ACCENT, true);
        head.addView(valueText);
        box.addView(head);
        String[] displayed = new String[(int) slots];
        for (int i = 0; i < slots; i++)
            displayed[i] = text(norm(lo + i * step));
        NumberPicker picker = new NumberPicker(c);
        picker.setMinValue(0);
        picker.setMaxValue((int) slots - 1);
        picker.setDisplayedValues(displayed);
        picker.setWrapSelectorWheel(false);
        picker.setDescendantFocusability(
                ViewGroup.FOCUS_BLOCK_DESCENDANTS);
        picker.setContentDescription(text(args[0]));
        LinearLayout.LayoutParams pp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(c, 150));
        pp.topMargin = dp(c, 8);
        box.addView(picker, pp);
        m.put("__picker", picker);
        m.put("__value_text", valueText);
        picker.setOnValueChangedListener((p, oldV, newV) -> {
            if (Boolean.TRUE.equals(m.get("__guard"))) return;
            double value = lo + newV * step;
            setValue(m, "value", norm(value));
            applyWheelText(m);
        });
        applyWheel(m);
        return box;
    }
    private static void applyWheelText(Map<String, Object> m) {
        TextView valueText = (TextView) m.get("__value_text");
        if (valueText != null)
            valueText.setText(text(m.get("value")));
    }
    private static void applyWheel(Map<String, Object> m) {
        NumberPicker picker = (NumberPicker) m.get("__picker");
        if (picker != null) {
            double lo = num(m.get("min")), step = num(m.get("step"));
            int index = (int) Math.round(
                    (num(m.get("value")) - lo) / step);
            index = Math.max(picker.getMinValue(),
                    Math.min(picker.getMaxValue(), index));
            if (picker.getValue() != index) {
                m.put("__guard", Boolean.TRUE);
                picker.setValue(index);
                m.put("__guard", Boolean.FALSE);
            }
        }
        applyWheelText(m);
    }
    public static Object wheelPickerValue(Object v) {
        return handle(v, "منتقي_رقم_عجلة",
                "قيمة_عجلة_رقم").get("value");
    }
    public static Object setWheelPicker(Object v, Object value) {
        Map<String, Object> m = handle(v, "منتقي_رقم_عجلة",
                "عين_عجلة_رقم");
        setValue(m, "value", norm(wheelSnap(m, value)));
        applyWheel(m);
        return m.get("value");
    }
    public static Object stepWheelPickerUp(Object v) {
        Map<String, Object> m = handle(v, "منتقي_رقم_عجلة",
                "زود_عجلة_رقم");
        return setWheelPicker(v,
                num(m.get("value")) + num(m.get("step")));
    }
    public static Object stepWheelPickerDown(Object v) {
        Map<String, Object> m = handle(v, "منتقي_رقم_عجلة",
                "نقص_عجلة_رقم");
        return setWheelPicker(v,
                num(m.get("value")) - num(m.get("step")));
    }

    // ---------------- شريط إحصائيات مصغر ----------------
    public static View miniStatStrip(ViewGroup parent, Object... a) {
        arity(a, 1, 1, "شريط_إحصائيات_مصغر");
        List<Map<String, Object>> stats = validateItems(a[0], 2, 4,
                "شريط_إحصائيات_مصغر بياخد من إحصائيتين لـ4",
                false, true);
        Context c = parent.getContext();
        LinearLayout strip = row(c);
        strip.setPadding(dp(c, 8), dp(c, 12), dp(c, 8), dp(c, 12));
        strip.setBackground(glassBg(c, SahlUI.GLASS_RADIUS));
        SahlUI.softShadow(strip, SahlUI.ELEVATION);
        parent.addView(strip, SahlUI.lp(parent, 10));
        SahlUI.enter(strip, parent.getChildCount());
        Map<String, Object> m = state(strip);
        m.put("__ui39", "شريط_إحصائيات_مصغر");
        m.put("items", stats);
        List<TextView> values = new ArrayList<>();
        m.put("__values", values);
        for (int i = 0; i < stats.size(); i++) {
            Map<String, Object> stat = stats.get(i);
            if (i > 0) {
                View divider = new View(c);
                divider.setBackgroundColor(SahlUI.OUTLINE);
                strip.addView(divider, new LinearLayout.LayoutParams(
                        dp(c, 1), dp(c, 44)));
            }
            LinearLayout cell = new LinearLayout(c);
            cell.setOrientation(LinearLayout.VERTICAL);
            cell.setGravity(Gravity.CENTER_HORIZONTAL);
            View ic = icon(c, text(stat.get("أيقونة")), 20,
                    SahlUI.ACCENT);
            LinearLayout.LayoutParams ip =
                    new LinearLayout.LayoutParams(dp(c, 20), dp(c, 20));
            ip.gravity = Gravity.CENTER_HORIZONTAL;
            ic.setLayoutParams(ip);
            cell.addView(ic);
            TextView value = label(c, text(stat.get("قيمة")), 17,
                    SahlUI.TEXT, true);
            value.setGravity(Gravity.CENTER);
            value.setPadding(0, dp(c, 4), 0, 0);
            cell.addView(value);
            TextView title = label(c, text(stat.get("عنوان")), 11.5f,
                    SahlUI.TEXT_DIM, false);
            title.setGravity(Gravity.CENTER);
            cell.addView(title);
            values.add(value);
            strip.addView(cell, weight());
        }
        return strip;
    }
    public static Object miniStatsValue(Object v) {
        Map<String, Object> m = handle(v, "شريط_إحصائيات_مصغر",
                "قيمة_إحصائيات_مصغرة");
        @SuppressWarnings("unchecked")
        List<Map<String, Object>> items =
                (List<Map<String, Object>>) m.get("items");
        List<Object> out = new ArrayList<>();
        for (Map<String, Object> item : items)
            out.add(new LinkedHashMap<>(item));
        return out;
    }
    public static Object setMiniStat(Object v, Object indexObj,
                                     Object value) {
        Map<String, Object> m = handle(v, "شريط_إحصائيات_مصغر",
                "عين_إحصائية_مصغرة");
        @SuppressWarnings("unchecked")
        List<Map<String, Object>> items =
                (List<Map<String, Object>>) m.get("items");
        int index = indexOf(items, indexObj, "إحصائية مصغرة");
        items.get(index).put("قيمة", value);
        @SuppressWarnings("unchecked")
        List<TextView> values = (List<TextView>) m.get("__values");
        if (values != null && index < values.size())
            values.get(index).setText(text(value));
        return value;
    }

    // ---------------- بطاقة عد تنازلي ----------------
    private static final class CountdownBarView extends View {
        double pct = 1;
        CountdownBarView(Context c) {
            super(c);
            setMinimumHeight(dp(c, 10));
        }
        @Override protected void onDraw(Canvas canvas) {
            super.onDraw(canvas);
            float w = getWidth(), h = getHeight();
            Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
            paint.setColor(SahlUI.SURFACE_HIGH);
            canvas.drawRoundRect(new RectF(0, 0, w, h),
                    h / 2, h / 2, paint);
            float fillW = (float) (w * Math.max(0, Math.min(1, pct)));
            if (fillW > 0) {
                paint.setColor(SahlUI.ACCENT);
                canvas.drawRoundRect(new RectF(0, 0, fillW, h),
                        h / 2, h / 2, paint);
            }
        }
    }
    public static View countdownCard(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        Object[] args = splitCb(a, cb);
        arity(args, 2, 2, "بطاقة_عد_تنازلي");
        long total = (long) num(args[1]);
        if (total <= 0)
            throw new RuntimeException(
                    "بطاقة_عد_تنازلي الثواني لازم تكون موجبة");
        Context c = parent.getContext();
        LinearLayout box = card(parent, true);
        Map<String, Object> m = state(box);
        m.put("__ui39", "بطاقة_عد_تنازلي");
        m.put("total", total);
        m.put("value", total);
        m.put("state", "جاهز");
        m.put("__cb", cb[0]);
        LinearLayout head = row(c);
        head.addView(icon(c, "schedule", 22, SahlUI.ACCENT));
        TextView title = label(c, text(args[0]), 15, SahlUI.TEXT, true);
        title.setPadding(dp(c, 8), 0, 0, 0);
        head.addView(title, weight());
        TextView stateText = label(c, "جاهز", 12, SahlUI.TEXT_DIM, true);
        head.addView(stateText);
        box.addView(head);
        TextView timeText = label(c, "", 34, SahlUI.TEXT, true);
        timeText.setGravity(Gravity.CENTER);
        timeText.setPadding(0, dp(c, 8), 0, dp(c, 4));
        box.addView(timeText);
        CountdownBarView bar = new CountdownBarView(c);
        box.addView(bar, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(c, 10)));
        LinearLayout controls = row(c);
        controls.setGravity(Gravity.CENTER);
        controls.setPadding(0, dp(c, 12), 0, 0);
        TextView start = pill(c, "ابدأ", true);
        TextView pause = pill(c, "إيقاف", false);
        TextView reset = pill(c, "تصفير", false);
        LinearLayout.LayoutParams cp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT,
                ViewGroup.LayoutParams.WRAP_CONTENT);
        cp.setMarginEnd(dp(c, 8));
        controls.addView(start, cp);
        LinearLayout.LayoutParams cp2 = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT,
                ViewGroup.LayoutParams.WRAP_CONTENT);
        cp2.setMarginEnd(dp(c, 8));
        controls.addView(pause, cp2);
        controls.addView(reset);
        box.addView(controls);
        m.put("__time_text", timeText);
        m.put("__state_text", stateText);
        m.put("__bar", bar);
        start.setOnClickListener(v -> startCountdown(box));
        pause.setOnClickListener(v -> pauseCountdown(box));
        reset.setOnClickListener(v -> resetCountdown(box));
        applyCountdown(m);
        return box;
    }
    private static void applyCountdown(Map<String, Object> m) {
        TextView timeText = (TextView) m.get("__time_text");
        TextView stateText = (TextView) m.get("__state_text");
        CountdownBarView bar = (CountdownBarView) m.get("__bar");
        if (timeText != null)
            timeText.setText(text(shortDuration(m.get("value"))));
        if (stateText != null)
            stateText.setText(text(m.get("state")));
        if (bar != null) {
            double total = num(m.get("total"));
            bar.pct = total == 0 ? 0 : num(m.get("value")) / total;
            bar.invalidate();
        }
    }
    private static void stopCountdownTimer(Map<String, Object> m) {
        Handler handler = (Handler) m.get("__handler");
        Runnable tick = (Runnable) m.get("__tick");
        if (handler != null && tick != null)
            handler.removeCallbacks(tick);
    }
    public static Object countdownValue(Object v) {
        return handle(v, "بطاقة_عد_تنازلي",
                "قيمة_عد_تنازلي").get("value");
    }
    public static Object countdownState(Object v) {
        return handle(v, "بطاقة_عد_تنازلي",
                "حالة_عد_تنازلي").get("state");
    }
    public static Object startCountdown(Object v) {
        Map<String, Object> m = handle(v, "بطاقة_عد_تنازلي",
                "ابدأ_عد_تنازلي");
        if ("خلص".equals(m.get("state")))
            m.put("value", m.get("total"));
        m.put("state", "شغال");
        applyCountdown(m);
        stopCountdownTimer(m);
        Handler handler = new Handler(Looper.getMainLooper());
        Runnable tick = new Runnable() {
            @Override public void run() {
                if (!"شغال".equals(m.get("state"))) return;
                advanceCountdown(v, 1L);
                if ("شغال".equals(m.get("state")))
                    handler.postDelayed(this, 1000);
            }
        };
        m.put("__handler", handler);
        m.put("__tick", tick);
        handler.postDelayed(tick, 1000);
        return Boolean.TRUE;
    }
    public static Object pauseCountdown(Object v) {
        Map<String, Object> m = handle(v, "بطاقة_عد_تنازلي",
                "اوقف_عد_تنازلي");
        boolean was = "شغال".equals(m.get("state"));
        if (was) {
            m.put("state", "موقوف");
            stopCountdownTimer(m);
            applyCountdown(m);
        }
        return was;
    }
    public static Object resetCountdown(Object v) {
        Map<String, Object> m = handle(v, "بطاقة_عد_تنازلي",
                "صفر_عد_تنازلي");
        stopCountdownTimer(m);
        m.put("value", m.get("total"));
        m.put("state", "جاهز");
        applyCountdown(m);
        return m.get("value");
    }
    public static Object advanceCountdown(Object v, Object seconds) {
        Map<String, Object> m = handle(v, "بطاقة_عد_تنازلي",
                "تقدم_عد_تنازلي");
        long step = Math.max(0, (long) num(seconds));
        long next = Math.max(0, (long) num(m.get("value")) - step);
        m.put("value", next);
        boolean finished = next == 0 && !"خلص".equals(m.get("state"));
        if (finished) {
            m.put("state", "خلص");
            stopCountdownTimer(m);
        }
        applyCountdown(m);
        if (finished) fire(m, 0L);
        return next;
    }
}
