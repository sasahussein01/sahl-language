package com.sahl.runtime;

import android.animation.ValueAnimator;
import android.app.Activity;
import android.app.DatePickerDialog;
import android.app.PictureInPictureParams;
import android.app.TimePickerDialog;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ActivityInfo;
import android.content.pm.PackageManager;
import android.content.res.Configuration;
import android.content.res.ColorStateList;
import android.graphics.Color;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.RippleDrawable;
import android.net.Uri;
import android.os.Build;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.provider.Settings;
import android.text.Editable;
import android.text.TextWatcher;
import android.util.DisplayMetrics;
import android.util.Rational;
import android.view.Gravity;
import android.view.HapticFeedbackConstants;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.view.animation.DecelerateInterpolator;
import android.view.inputmethod.InputMethodManager;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.HorizontalScrollView;
import android.widget.LinearLayout;
import android.widget.TextView;

import java.util.ArrayList;
import java.util.Calendar;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * موجة 37 — أندرويد وتصميم: منتقي تاريخ/وقت بحوارات نظام، منتقي لون،
 * عداد وتقدم متحركان، صورة رمزية بحالة، بطاقة قابلة للسحب، إجراءات
 * سريعة، مؤشر نقاط، تنبيه هادي، بحث باقتراحات، عارض ويب زجاجي،
 * شريط إجراء زجاجي، شارة حالة + ألوان/حركة نقية وأدوات نافذة.
 * نفس دلالات sahl_lang/wave37_design.py.
 * حدود: عارض الويب جافاسكربت مقفولة افتراضياً وhttps بس؛ الصورة
 * داخل صورة بترجع غلط لو الجهاز/المانيفست مش داعمينها.
 */
public final class SahlWave37 {
    private SahlWave37() {}

    private static int dp(Context c, float v) { return SahlUI.dp(c, v); }
    private static String text(Object v) { return SahlRT.text(v); }
    private static double num(Object v) {
        return v instanceof Number ? SahlRT.num(v) : 0;
    }
    private static Object norm(double v) {
        return v == Math.floor(v) && Math.abs(v) < 9e15
                ? (Object) (long) v : (Object) v;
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
            if (kind.equals(m.get("__ui37"))) return m;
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
    private static LinearLayout card(ViewGroup parent) {
        Context c = parent.getContext();
        LinearLayout box = new LinearLayout(c);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(dp(c, 16), dp(c, 14), dp(c, 16), dp(c, 16));
        box.setBackground(bg(c, SahlUI.SURFACE, SahlUI.RADIUS));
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
    private static Button pill(Context c, String s, boolean primary) {
        Button b = new Button(c);
        b.setText(s);
        b.setAllCaps(false);
        b.setTextSize(13.5f * SahlUI.FONT_SCALE);
        b.setTypeface(SahlUI.font(primary));
        b.setTextColor(primary ? SahlUI.ON_ACCENT : SahlUI.TEXT);
        b.setMinHeight(dp(c, 48));
        b.setPadding(dp(c, 16), dp(c, 8), dp(c, 16), dp(c, 8));
        GradientDrawable g = SahlUI.rounded(
                primary ? SahlUI.ACCENT : SahlUI.SURFACE_HIGH, 999, c);
        b.setBackground(new RippleDrawable(
                ColorStateList.valueOf(0x22000000), g, null));
        b.setContentDescription(s);
        return b;
    }
    private static void press(View v) {
        if (SahlUI.reducedMotion(v.getContext())) return;
        v.animate().scaleX(0.97f).scaleY(0.97f).setDuration(90)
                .withEndAction(() -> v.animate().scaleX(1f).scaleY(1f)
                        .setDuration(140).start()).start();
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
    private static Activity activity(Context c) {
        if (c instanceof Activity) return (Activity) c;
        return SahlRT.activity;
    }

    // ---------------- نقي: ألوان وتصميم وحركة ----------------
    public static String parseColor(Object v) {
        String raw = text(v).trim().toUpperCase();
        if (!raw.matches("#[0-9A-F]{6}"))
            throw new RuntimeException(
                    "«لون» لون #RRGGBB، جاله " + text(v));
        return raw;
    }
    public static Object mixColor(Object a, Object b) {
        return mixColor(a, b, 0.5);
    }
    public static Object mixColor(Object a, Object b, Object ratio) {
        String ca = parseColor(a), cb = parseColor(b);
        double r = Math.max(0, Math.min(1, num(ratio)));
        int[] out = new int[3];
        for (int i = 0; i < 3; i++) {
            int va = Integer.parseInt(ca.substring(1 + i * 2, 3 + i * 2), 16);
            int vb = Integer.parseInt(cb.substring(1 + i * 2, 3 + i * 2), 16);
            out[i] = (int) Math.floor(va + (vb - va) * r + 0.5);
        }
        return String.format("#%02X%02X%02X", out[0], out[1], out[2]);
    }
    public static Object darkenColor(Object c) {
        return darkenColor(c, 0.2);
    }
    public static Object darkenColor(Object c, Object amount) {
        return mixColor(c, "#000000", amount);
    }
    public static Object lightenColor(Object c) {
        return lightenColor(c, 0.2);
    }
    public static Object lightenColor(Object c, Object amount) {
        return mixColor(c, "#FFFFFF", amount);
    }
    private static Map<String, Object> map(Object... kv) {
        Map<String, Object> m = new LinkedHashMap<>();
        for (int i = 0; i + 1 < kv.length; i += 2)
            m.put(String.valueOf(kv[i]), kv[i + 1]);
        return m;
    }
    public static Object calmDesignSpec() { return calmDesignSpec("فاتح"); }
    public static Object calmDesignSpec(Object nameObj) {
        String name = text(nameObj).trim();
        switch (name) {
            case "light": name = "فاتح"; break;
            case "dark": name = "داكن"; break;
            case "sand": name = "رملي"; break;
            case "ocean": name = "بحري"; break;
            default: break;
        }
        Map<String, Object> m;
        switch (name) {
            case "فاتح": m = map("خلفية", "#FBFBF9", "سطح", "#FFFFFF",
                    "سطح_عالي", "#F1F1EE", "نص", "#1B1B19",
                    "نص_باهت", "#6F6F6A", "أساسي", "#256B57",
                    "أساسي_ناعم", "#E3EFE9", "حدود", "#E7E7E2",
                    "حواف", 24L, "مسافة", 16L, "ظل", 2L); break;
            case "داكن": m = map("خلفية", "#141614", "سطح", "#1E211F",
                    "سطح_عالي", "#2A2E2B", "نص", "#F2F2EE",
                    "نص_باهت", "#A8ABA4", "أساسي", "#7FB8A2",
                    "أساسي_ناعم", "#24352E", "حدود", "#333834",
                    "حواف", 24L, "مسافة", 16L, "ظل", 2L); break;
            case "رملي": m = map("خلفية", "#FAF6EF", "سطح", "#FFFFFF",
                    "سطح_عالي", "#F1E9DA", "نص", "#26211A",
                    "نص_باهت", "#7A7264", "أساسي", "#8A6D3B",
                    "أساسي_ناعم", "#F0E6D2", "حدود", "#E6DCC8",
                    "حواف", 26L, "مسافة", 16L, "ظل", 2L); break;
            case "بحري": m = map("خلفية", "#F6F9FA", "سطح", "#FFFFFF",
                    "سطح_عالي", "#E8EFF2", "نص", "#182227",
                    "نص_باهت", "#63737C", "أساسي", "#2F6178",
                    "أساسي_ناعم", "#DFEBF0", "حدود", "#DCE6EA",
                    "حواف", 24L, "مسافة", 16L, "ظل", 2L); break;
            default: throw new RuntimeException(
                    "مواصفة تصميم مش معروفة «" + text(nameObj)
                    + "» — المتاح: فاتح، داكن، رملي، بحري");
        }
        m.put("اسم", name);
        m.put("زجاج", map("شفافية", 0.55, "ضبابية", 18L,
                "حواف", 28L, "لمعة", 0.35));
        return m;
    }
    public static Object motionSpec() { return motionSpec("ظهور"); }
    public static Object motionSpec(Object nameObj) {
        String name = text(nameObj).trim();
        switch (name) {
            case "fade": name = "ظهور"; break;
            case "slide": name = "انزلاق"; break;
            case "pulse": name = "نبض"; break;
            case "press": name = "ضغط"; break;
            case "counter": name = "عداد"; break;
            case "progress": name = "تقدم"; break;
            default: break;
        }
        Map<String, Object> m;
        switch (name) {
            case "ظهور": m = map("مدة", 240L, "تسارع", "تباطؤ",
                    "انزلاق", 12L, "شفافية_من", 0L); break;
            case "انزلاق": m = map("مدة", 280L, "تسارع", "تباطؤ",
                    "انزلاق", 28L, "شفافية_من", 0L); break;
            case "نبض": m = map("مدة", 180L, "تسارع", "مرن",
                    "تكبير", 1.04); break;
            case "ضغط": m = map("مدة", 120L, "تسارع", "تباطؤ",
                    "تكبير", 0.97); break;
            case "عداد": m = map("مدة", 700L, "تسارع", "تباطؤ"); break;
            case "تقدم": m = map("مدة", 600L, "تسارع", "تباطؤ"); break;
            default: throw new RuntimeException(
                    "حركة مش معروفة «" + text(nameObj)
                    + "» — المتاح: ظهور، انزلاق، نبض، ضغط، عداد، تقدم");
        }
        m.put("اسم", name);
        return m;
    }
    public static Object responsiveSize(Object v) {
        return responsiveSize(v, 400);
    }
    public static Object responsiveSize(Object v, Object width) {
        double w = num(width);
        double factor = w > 320
                ? Math.max(0.85, Math.min(1.25,
                        0.85 + (w - 320) / 520 * 0.4)) : 0.85;
        return norm(Math.floor(num(v) * factor * 10 + 0.5) / 10);
    }
    public static Object validDate(Object v) {
        String[] p = text(v).trim().split("-");
        if (p.length != 3 || p[0].length() != 4) return false;
        try {
            int y = Integer.parseInt(p[0]);
            int mo = Integer.parseInt(p[1]);
            int d = Integer.parseInt(p[2]);
            if (mo < 1 || mo > 12 || d < 1) return false;
            int[] days = {31, (y % 4 == 0 && (y % 100 != 0
                    || y % 400 == 0)) ? 29 : 28, 31, 30, 31, 30,
                    31, 31, 30, 31, 30, 31};
            return d <= days[mo - 1];
        } catch (NumberFormatException e) { return false; }
    }
    public static Object validTime(Object v) {
        String[] p = text(v).trim().split(":");
        if (p.length != 2) return false;
        try {
            int h = Integer.parseInt(p[0]);
            int mi = Integer.parseInt(p[1]);
            return h >= 0 && h <= 23 && mi >= 0 && mi <= 59
                    && p[1].length() == 2;
        } catch (NumberFormatException e) { return false; }
    }
    private static String normalizeDate(Object v) {
        if (!(Boolean) validDate(v))
            throw new RuntimeException("تاريخ مش سليم «" + text(v)
                    + "» — الصيغة YYYY-MM-DD زي \"2026-12-24\"");
        return text(v).trim();
    }
    private static String normalizeTime(Object v) {
        if (!(Boolean) validTime(v))
            throw new RuntimeException("وقت مش سليم «" + text(v)
                    + "» — الصيغة HH:MM زي \"09:30\"");
        String[] p = text(v).trim().split(":");
        return String.format("%02d:%02d",
                Integer.parseInt(p[0]), Integer.parseInt(p[1]));
    }
    public static Object time12(Object v) {
        String t = normalizeTime(v);
        int h = Integer.parseInt(t.substring(0, 2));
        return (h % 12 == 0 ? 12 : h % 12) + t.substring(2)
                + (h < 12 ? " ص" : " م");
    }
    private static String normalizeStatus(Object v) {
        String s = text(v).trim();
        switch (s) {
            case "online": case "متاح": s = "متصل"; break;
            case "busy": s = "مشغول"; break;
            case "away": s = "بعيد"; break;
            case "offline": s = "غير_متاح"; break;
            default: break;
        }
        if (!s.equals("متصل") && !s.equals("مشغول")
                && !s.equals("بعيد") && !s.equals("غير_متاح"))
            throw new RuntimeException("حالة مش معروفة «" + text(v)
                    + "» — المتاح: متصل، مشغول، بعيد، غير_متاح");
        return s;
    }
    private static int statusColor(String s) {
        switch (s) {
            case "متصل": return 0xFF2E7D5B;
            case "مشغول": return 0xFFB3543F;
            case "بعيد": return 0xFFC9A86A;
            default: return 0xFF9A9A94;
        }
    }
    private static String normalizeBanner(Object v) {
        String s = text(v).trim();
        switch (s) {
            case "info": s = "معلومة"; break;
            case "success": s = "نجاح"; break;
            case "warning": s = "تحذير"; break;
            case "error": s = "خطأ"; break;
            default: break;
        }
        if (!s.equals("معلومة") && !s.equals("نجاح")
                && !s.equals("تحذير") && !s.equals("خطأ"))
            throw new RuntimeException("نوع تنبيه مش معروف «" + text(v)
                    + "» — المتاح: معلومة، نجاح، تحذير، خطأ");
        return s;
    }
    private static int[] bannerColors(String kind) {
        switch (kind) {
            case "نجاح": return new int[]{0xFFE3EFE9, 0xFF256B57};
            case "تحذير": return new int[]{0xFFF5EEDD, 0xFF8A6D2F};
            case "خطأ": return new int[]{0xFFF3E4DF, 0xFF9C4A38};
            default: return new int[]{0xFFE8EFEA, 0xFF256B57};
        }
    }

    // ---------------- منتقيات ----------------
    public static View datePicker(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        Object[] args = splitCb(a, cb);
        if (args.length < 1 || args.length > 2)
            throw new RuntimeException(
                    "منتقي_تاريخ بياخد عنوان وتاريخ اختياري ورد اختياري");
        Context c = parent.getContext();
        Calendar now = Calendar.getInstance();
        String initial = args.length > 1 ? normalizeDate(args[1])
                : String.format("%04d-%02d-%02d", now.get(Calendar.YEAR),
                        now.get(Calendar.MONTH) + 1,
                        now.get(Calendar.DAY_OF_MONTH));
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        m.put("__ui37", "منتقي_تاريخ");
        m.put("value", initial);
        m.put("__cb", cb[0]);
        LinearLayout r = row(c);
        r.addView(icon(c, "schedule", 22, SahlUI.ACCENT));
        TextView t = label(c, text(args[0]), 15, SahlUI.TEXT, true);
        t.setPadding(dp(c, 10), 0, dp(c, 10), 0);
        r.addView(t, weight());
        Button b = pill(c, initial, false);
        m.put("__btn", b);
        b.setOnClickListener(v -> {
            press(b);
            String cur = String.valueOf(m.get("value"));
            String[] p = cur.split("-");
            Activity act = activity(c);
            if (act == null) return;
            new DatePickerDialog(act, (view, y, mo, d) -> {
                String val = String.format("%04d-%02d-%02d",
                        y, mo + 1, d);
                b.setText(val);
                setValue(m, "value", val);
            }, Integer.parseInt(p[0]), Integer.parseInt(p[1]) - 1,
                    Integer.parseInt(p[2])).show();
        });
        r.addView(b);
        box.addView(r);
        return box;
    }
    public static Object dateValue(Object v) {
        return handle(v, "منتقي_تاريخ", "قيمة_تاريخ").get("value");
    }
    public static Object setDate(Object v, Object value) {
        Map<String, Object> m = handle(v, "منتقي_تاريخ", "عين_تاريخ");
        String val = normalizeDate(value);
        Object b = m.get("__btn");
        if (b instanceof Button) ((Button) b).setText(val);
        setValue(m, "value", val);
        return val;
    }
    public static View timePicker(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        Object[] args = splitCb(a, cb);
        if (args.length < 1 || args.length > 2)
            throw new RuntimeException(
                    "منتقي_وقت بياخد عنوان ووقت اختياري ورد اختياري");
        Context c = parent.getContext();
        String initial = args.length > 1
                ? normalizeTime(args[1]) : "09:00";
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        m.put("__ui37", "منتقي_وقت");
        m.put("value", initial);
        m.put("__cb", cb[0]);
        LinearLayout r = row(c);
        r.addView(icon(c, "schedule", 22, SahlUI.ACCENT));
        TextView t = label(c, text(args[0]), 15, SahlUI.TEXT, true);
        t.setPadding(dp(c, 10), 0, dp(c, 10), 0);
        r.addView(t, weight());
        Button b = pill(c, String.valueOf(time12(initial)), false);
        m.put("__btn", b);
        b.setOnClickListener(v -> {
            press(b);
            String cur = String.valueOf(m.get("value"));
            Activity act = activity(c);
            if (act == null) return;
            new TimePickerDialog(act, (view, h, mi) -> {
                String val = String.format("%02d:%02d", h, mi);
                b.setText(String.valueOf(time12(val)));
                setValue(m, "value", val);
            }, Integer.parseInt(cur.substring(0, 2)),
                    Integer.parseInt(cur.substring(3, 5)), false).show();
        });
        r.addView(b);
        box.addView(r);
        return box;
    }
    public static Object timeValue(Object v) {
        return handle(v, "منتقي_وقت", "قيمة_وقت").get("value");
    }
    public static Object setTime(Object v, Object value) {
        Map<String, Object> m = handle(v, "منتقي_وقت", "عين_وقت");
        String val = normalizeTime(value);
        Object b = m.get("__btn");
        if (b instanceof Button)
            ((Button) b).setText(String.valueOf(time12(val)));
        setValue(m, "value", val);
        return val;
    }
    private static final String[] DEFAULT_PALETTE = {
            "#256B57", "#4E8A74", "#8AA899", "#C9A86A",
            "#7A8BA0", "#A9714B", "#5B7A99", "#3E4A44"};
    public static View colorPicker(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        Object[] args = splitCb(a, cb);
        if (args.length < 1 || args.length > 3)
            throw new RuntimeException(
                    "منتقي_لون بياخد عنوان ولون ولوحة اختياريين ورد");
        Context c = parent.getContext();
        String initial = DEFAULT_PALETTE[0];
        List<String> palette = new ArrayList<>();
        for (String s : DEFAULT_PALETTE) palette.add(s);
        for (int i = 1; i < args.length; i++) {
            if (args[i] instanceof List) {
                List<?> list = (List<?>) args[i];
                if (list.size() < 2 || list.size() > 12)
                    throw new RuntimeException(
                            "لوحة الألوان قائمة من لونين لـ12 لون #RRGGBB");
                palette.clear();
                for (Object o : list) palette.add(parseColor(o));
            } else initial = parseColor(args[i]);
        }
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        m.put("__ui37", "منتقي_لون");
        m.put("value", initial);
        m.put("__cb", cb[0]);
        LinearLayout head = row(c);
        head.addView(icon(c, "palette", 22, SahlUI.ACCENT));
        TextView t = label(c, text(args[0]), 15, SahlUI.TEXT, true);
        t.setPadding(dp(c, 10), 0, dp(c, 10), 0);
        head.addView(t, weight());
        TextView hex = label(c, initial, 13, SahlUI.TEXT_DIM, false);
        m.put("__hex", hex);
        head.addView(hex);
        box.addView(head);
        HorizontalScrollView scroll = new HorizontalScrollView(c);
        scroll.setHorizontalScrollBarEnabled(false);
        LinearLayout swatches = row(c);
        swatches.setPadding(0, dp(c, 12), 0, dp(c, 2));
        List<View> views = new ArrayList<>();
        m.put("__swatches", views);
        m.put("__palette", palette);
        for (String color : palette) {
            View sw = new View(c);
            int size = dp(c, 44);
            LinearLayout.LayoutParams p =
                    new LinearLayout.LayoutParams(size, size);
            p.setMarginEnd(dp(c, 10));
            sw.setLayoutParams(p);
            sw.setContentDescription("لون " + color);
            sw.setOnClickListener(v -> {
                press(sw);
                applyColorSelection(m, color);
                setValue(m, "value", color);
            });
            views.add(sw);
            swatches.addView(sw);
        }
        scroll.addView(swatches);
        box.addView(scroll);
        applyColorSelection(m, initial);
        return box;
    }
    @SuppressWarnings("unchecked")
    private static void applyColorSelection(Map<String, Object> m,
                                            String selected) {
        List<View> views = (List<View>) m.get("__swatches");
        List<String> palette = (List<String>) m.get("__palette");
        if (views == null || palette == null) return;
        for (int i = 0; i < views.size(); i++) {
            View sw = views.get(i);
            GradientDrawable g = new GradientDrawable();
            g.setShape(GradientDrawable.OVAL);
            g.setColor(Color.parseColor(palette.get(i)));
            boolean sel = palette.get(i).equals(selected);
            g.setStroke(dp(sw.getContext(), sel ? 3 : 1),
                    sel ? SahlUI.ACCENT : SahlUI.OUTLINE);
            sw.setBackground(g);
            sw.setScaleX(sel ? 1.08f : 1f);
            sw.setScaleY(sel ? 1.08f : 1f);
        }
        Object hex = m.get("__hex");
        if (hex instanceof TextView) ((TextView) hex).setText(selected);
    }
    public static Object colorValue(Object v) {
        return handle(v, "منتقي_لون", "قيمة_لون").get("value");
    }
    public static Object setColor(Object v, Object value) {
        Map<String, Object> m = handle(v, "منتقي_لون", "عين_لون");
        String val = parseColor(value);
        applyColorSelection(m, val);
        setValue(m, "value", val);
        return val;
    }

    // ---------------- عداد وتقدم متحركان ----------------
    private static String formatCounter(double v, String suffix) {
        String s = v == Math.floor(v)
                ? String.valueOf((long) v)
                : String.format("%.1f", v);
        return suffix.isEmpty() ? s : s + " " + suffix;
    }
    private static void animateCounter(Map<String, Object> m,
                                       double from, double to) {
        Object tv = m.get("__value_tv");
        if (!(tv instanceof TextView)) return;
        TextView t = (TextView) tv;
        String suffix = String.valueOf(m.getOrDefault("suffix", ""));
        if (SahlUI.reducedMotion(t.getContext()) || from == to) {
            t.setText(formatCounter(to, suffix));
            return;
        }
        ValueAnimator anim = ValueAnimator.ofFloat(
                (float) from, (float) to);
        anim.setDuration(700);
        anim.setInterpolator(new DecelerateInterpolator());
        anim.addUpdateListener(x -> t.setText(formatCounter(
                ((Float) x.getAnimatedValue()).doubleValue(), suffix)));
        anim.start();
    }
    public static View animatedCounter(ViewGroup parent, Object... a) {
        if (a.length < 2 || a.length > 3)
            throw new RuntimeException(
                    "عداد_متحرك بياخد عنوان وقيمة ولاحقة اختيارية");
        Context c = parent.getContext();
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        double value = num(a[1]);
        m.put("__ui37", "عداد_متحرك");
        m.put("value", norm(value));
        m.put("suffix", a.length > 2 ? text(a[2]) : "");
        box.addView(label(c, text(a[0]), 13, SahlUI.TEXT_DIM, false));
        TextView big = label(c, "0", 30, SahlUI.TEXT, true);
        big.setPadding(0, dp(c, 4), 0, 0);
        box.addView(big);
        m.put("__value_tv", big);
        animateCounter(m, 0, value);
        return box;
    }
    public static Object counterValue(Object v) {
        return handle(v, "عداد_متحرك", "قيمة_عداد_متحرك").get("value");
    }
    public static Object setCounter(Object v, Object value) {
        Map<String, Object> m = handle(
                v, "عداد_متحرك", "عين_عداد_متحرك");
        double from = num(m.get("value"));
        double to = num(value);
        m.put("value", norm(to));
        animateCounter(m, from, to);
        return norm(to);
    }
    public static View animatedProgress(ViewGroup parent, Object... a) {
        if (a.length != 2)
            throw new RuntimeException(
                    "تقدم_متحرك بياخد عنوان ونسبة 0..100");
        Context c = parent.getContext();
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        double value = Math.max(0, Math.min(100, num(a[1])));
        m.put("__ui37", "تقدم_متحرك");
        m.put("value", norm(value));
        LinearLayout head = row(c);
        head.addView(label(c, text(a[0]), 14, SahlUI.TEXT, true),
                weight());
        TextView pct = label(c, (long) value + "%", 13,
                SahlUI.ACCENT, true);
        head.addView(pct);
        box.addView(head);
        FrameLayout track = new FrameLayout(c);
        track.setBackground(bg(c, SahlUI.SURFACE_HIGH, 999));
        LinearLayout.LayoutParams tp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(c, 10));
        tp.topMargin = dp(c, 12);
        box.addView(track, tp);
        View fill = new View(c);
        fill.setBackground(SahlUI.rounded(SahlUI.ACCENT, 999, c));
        track.addView(fill, new FrameLayout.LayoutParams(
                0, ViewGroup.LayoutParams.MATCH_PARENT));
        m.put("__track", track);
        m.put("__fill", fill);
        m.put("__pct", pct);
        track.post(() -> animateProgress(m, 0, value));
        return box;
    }
    private static void animateProgress(Map<String, Object> m,
                                        double from, double to) {
        Object trackObj = m.get("__track");
        Object fillObj = m.get("__fill");
        Object pctObj = m.get("__pct");
        if (!(trackObj instanceof View) || !(fillObj instanceof View))
            return;
        View track = (View) trackObj;
        View fill = (View) fillObj;
        int width = track.getWidth();
        if (width <= 0) {
            track.post(() -> animateProgress(m, from, to));
            return;
        }
        java.util.function.DoubleConsumer apply = pct -> {
            ViewGroup.LayoutParams p = fill.getLayoutParams();
            p.width = (int) (width * pct / 100.0);
            fill.setLayoutParams(p);
            if (pctObj instanceof TextView)
                ((TextView) pctObj).setText((long) Math.round(pct) + "%");
        };
        if (SahlUI.reducedMotion(track.getContext()) || from == to) {
            apply.accept(to);
            return;
        }
        ValueAnimator anim = ValueAnimator.ofFloat(
                (float) from, (float) to);
        anim.setDuration(600);
        anim.setInterpolator(new DecelerateInterpolator());
        anim.addUpdateListener(x -> apply.accept(
                ((Float) x.getAnimatedValue()).doubleValue()));
        anim.start();
    }
    public static Object animatedProgressValue(Object v) {
        return handle(v, "تقدم_متحرك", "قيمة_تقدم_متحرك").get("value");
    }
    public static Object setAnimatedProgress(Object v, Object value) {
        Map<String, Object> m = handle(
                v, "تقدم_متحرك", "عين_تقدم_متحرك");
        double from = num(m.get("value"));
        double to = Math.max(0, Math.min(100, num(value)));
        m.put("value", norm(to));
        animateProgress(m, from, to);
        return norm(to);
    }

    // ---------------- صورة رمزية وشارة وتنبيه ----------------
    private static String initials(String name) {
        String[] parts = name.trim().split("\\s+");
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < Math.min(2, parts.length); i++)
            if (!parts[i].isEmpty()) sb.append(parts[i].charAt(0));
        return sb.length() == 0 ? "؟" : sb.toString();
    }
    public static View avatarStatus(ViewGroup parent, Object... a) {
        if (a.length < 1 || a.length > 3)
            throw new RuntimeException(
                    "صورة_رمزية_حالة بتاخد اسم وحالة وحجم اختياريين");
        Context c = parent.getContext();
        String name = text(a[0]);
        String status = a.length > 1
                ? normalizeStatus(a[1]) : "متصل";
        int sizeDp = a.length > 2
                ? (int) Math.max(36, Math.min(96, num(a[2]))) : 52;
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        m.put("__ui37", "صورة_رمزية_حالة");
        m.put("status", status);
        LinearLayout r = row(c);
        FrameLayout frame = new FrameLayout(c);
        int size = dp(c, sizeDp);
        frame.setLayoutParams(new LinearLayout.LayoutParams(size, size));
        TextView circle = label(c, initials(name), sizeDp * 0.36f,
                SahlUI.ACCENT, true);
        circle.setGravity(Gravity.CENTER);
        GradientDrawable circ = new GradientDrawable();
        circ.setShape(GradientDrawable.OVAL);
        circ.setColor(SahlUI.ACCENT_SOFT);
        circ.setStroke(dp(c, 1), SahlUI.OUTLINE);
        circle.setBackground(circ);
        frame.addView(circle, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT));
        View dot = new View(c);
        int dotSize = dp(c, Math.max(12, sizeDp / 4));
        FrameLayout.LayoutParams dp2 =
                new FrameLayout.LayoutParams(dotSize, dotSize);
        dp2.gravity = Gravity.BOTTOM | Gravity.END;
        frame.addView(dot, dp2);
        m.put("__dot", dot);
        r.addView(frame);
        LinearLayout texts = new LinearLayout(c);
        texts.setOrientation(LinearLayout.VERTICAL);
        texts.setPadding(dp(c, 12), 0, dp(c, 12), 0);
        texts.addView(label(c, name, 15, SahlUI.TEXT, true));
        TextView st = label(c, status, 12.5f, SahlUI.TEXT_DIM, false);
        texts.addView(st);
        m.put("__status_tv", st);
        r.addView(texts, weight());
        box.addView(r);
        applyAvatarStatus(m, status);
        box.setContentDescription(name + "، " + status);
        return box;
    }
    private static void applyAvatarStatus(Map<String, Object> m,
                                          String status) {
        Object dot = m.get("__dot");
        if (dot instanceof View) {
            GradientDrawable g = new GradientDrawable();
            g.setShape(GradientDrawable.OVAL);
            g.setColor(statusColor(status));
            g.setStroke(dp(((View) dot).getContext(), 2), SahlUI.SURFACE);
            ((View) dot).setBackground(g);
        }
        Object tv = m.get("__status_tv");
        if (tv instanceof TextView) ((TextView) tv).setText(status);
    }
    public static Object avatarStatusValue(Object v) {
        return handle(v, "صورة_رمزية_حالة", "حالة_صورة_رمزية")
                .get("status");
    }
    public static Object setAvatarStatus(Object v, Object value) {
        Map<String, Object> m = handle(
                v, "صورة_رمزية_حالة", "عين_حالة_رمزية");
        String status = normalizeStatus(value);
        m.put("status", status);
        applyAvatarStatus(m, status);
        return status;
    }
    public static View statusBadge(ViewGroup parent, Object... a) {
        if (a.length < 1 || a.length > 2)
            throw new RuntimeException(
                    "شارة_حالة بتاخد نص ونوع اختياري");
        Context c = parent.getContext();
        String kind = a.length > 1 ? normalizeBanner(a[1]) : "معلومة";
        LinearLayout wrap = row(c);
        TextView badge = label(c, text(a[0]), 12.5f,
                bannerColors(kind)[1], true);
        badge.setPadding(dp(c, 12), dp(c, 6), dp(c, 12), dp(c, 6));
        badge.setBackground(bg(c, bannerColors(kind)[0], 999));
        wrap.addView(badge);
        parent.addView(wrap, SahlUI.lp(parent, 8));
        Map<String, Object> m = state(wrap);
        m.put("__ui37", "شارة_حالة");
        m.put("text", text(a[0]));
        m.put("kind", kind);
        m.put("__badge", badge);
        SahlUI.enter(wrap, parent.getChildCount());
        return wrap;
    }
    public static Object setStatusBadge(Object v, Object textValue) {
        return setStatusBadge(v, textValue, null);
    }
    public static Object setStatusBadge(Object v, Object textValue,
                                        Object kindValue) {
        Map<String, Object> m = handle(v, "شارة_حالة", "عين_شارة_حالة");
        String kind = kindValue == null
                ? String.valueOf(m.get("kind"))
                : normalizeBanner(kindValue);
        m.put("text", text(textValue));
        m.put("kind", kind);
        Object b = m.get("__badge");
        if (b instanceof TextView) {
            TextView badge = (TextView) b;
            badge.setText(text(textValue));
            badge.setTextColor(bannerColors(kind)[1]);
            badge.setBackground(bg(badge.getContext(),
                    bannerColors(kind)[0], 999));
        }
        return text(textValue);
    }
    public static View calmBanner(ViewGroup parent, Object... a) {
        if (a.length < 2 || a.length > 3)
            throw new RuntimeException(
                    "تنبيه_هادي بياخد نوع وعنوان ونص اختياري");
        Context c = parent.getContext();
        String kind = normalizeBanner(a[0]);
        int[] colors = bannerColors(kind);
        LinearLayout box = new LinearLayout(c);
        box.setOrientation(LinearLayout.HORIZONTAL);
        box.setGravity(Gravity.CENTER_VERTICAL);
        box.setPadding(dp(c, 14), dp(c, 12), dp(c, 10), dp(c, 12));
        box.setBackground(bg(c, colors[0], SahlUI.RADIUS));
        parent.addView(box, SahlUI.lp(parent, 10));
        Map<String, Object> m = state(box);
        m.put("__ui37", "تنبيه_هادي");
        m.put("kind", kind);
        m.put("title", text(a[1]));
        m.put("dismissed", false);
        box.addView(icon(c, kind.equals("نجاح")
                ? "check_circle" : "info", 22, colors[1]));
        LinearLayout texts = new LinearLayout(c);
        texts.setOrientation(LinearLayout.VERTICAL);
        texts.setPadding(dp(c, 10), 0, dp(c, 10), 0);
        texts.addView(label(c, text(a[1]), 14.5f, SahlUI.TEXT, true));
        if (a.length > 2 && !text(a[2]).isEmpty())
            texts.addView(label(c, text(a[2]), 12.5f,
                    SahlUI.TEXT_DIM, false));
        box.addView(texts, weight());
        Button close = pill(c, "إغلاق", false);
        close.setMinHeight(dp(c, 44));
        close.setOnClickListener(v -> {
            m.put("dismissed", true);
            box.animate().alpha(0f).setDuration(180)
                    .withEndAction(() -> box.setVisibility(View.GONE))
                    .start();
        });
        box.addView(close);
        SahlUI.enter(box, parent.getChildCount());
        return box;
    }
    public static Object bannerState(Object v) {
        Map<String, Object> m = handle(
                v, "تنبيه_هادي", "حالة_تنبيه_هادي");
        return map("نوع", m.get("kind"), "عنوان", m.get("title"),
                "مغلق", m.get("dismissed"));
    }
    public static Object dismissBanner(Object v) {
        Map<String, Object> m = handle(
                v, "تنبيه_هادي", "اغلق_تنبيه_هادي");
        m.put("dismissed", true);
        if (v instanceof View) ((View) v).setVisibility(View.GONE);
        return true;
    }

    // ---------------- سحب وإجراءات ونقاط وبحث ----------------
    public static View swipeCard(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        Object[] args = splitCb(a, cb);
        if (args.length != 2)
            throw new RuntimeException(
                    "بطاقة_قابلة_للسحب بتاخد عنوان ونص ورد اختياري");
        Context c = parent.getContext();
        FrameLayout frame = new FrameLayout(c);
        parent.addView(frame, SahlUI.lp(parent, 10));
        Map<String, Object> m = state(frame);
        m.put("__ui37", "بطاقة_قابلة_للسحب");
        m.put("state", "ظاهرة");
        m.put("__cb", cb[0]);
        LinearLayout behind = row(c);
        behind.setPadding(dp(c, 18), dp(c, 14), dp(c, 18), dp(c, 14));
        behind.setBackground(bg(c, SahlUI.ACCENT_SOFT, SahlUI.RADIUS));
        TextView archive = label(c, "أرشفة", 13,
                SahlUI.ACCENT, true);
        TextView delete = label(c, "حذف", 13, 0xFF9C4A38, true);
        delete.setGravity(Gravity.END);
        behind.addView(archive, weight());
        behind.addView(delete, weight());
        frame.addView(behind, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT));
        LinearLayout front = new LinearLayout(c);
        front.setOrientation(LinearLayout.VERTICAL);
        front.setPadding(dp(c, 16), dp(c, 14), dp(c, 16), dp(c, 16));
        front.setBackground(bg(c, SahlUI.SURFACE, SahlUI.RADIUS));
        SahlUI.softShadow(front, SahlUI.ELEVATION);
        front.addView(label(c, text(args[0]), 15, SahlUI.TEXT, true));
        front.addView(label(c, text(args[1]), 13,
                SahlUI.TEXT_DIM, false));
        TextView hint = label(c, "اسحب يمين للأرشفة أو شمال للحذف",
                11.5f, SahlUI.TEXT_DIM, false);
        hint.setPadding(0, dp(c, 8), 0, 0);
        front.addView(hint);
        frame.addView(front, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT));
        m.put("__front", front);
        final float[] downX = {0};
        front.setOnTouchListener((v, event) -> {
            switch (event.getActionMasked()) {
                case MotionEvent.ACTION_DOWN:
                    downX[0] = event.getRawX();
                    return true;
                case MotionEvent.ACTION_MOVE: {
                    float dx = event.getRawX() - downX[0];
                    float max = dp(c, 160);
                    front.setTranslationX(
                            Math.max(-max, Math.min(max, dx)));
                    return true;
                }
                case MotionEvent.ACTION_UP:
                case MotionEvent.ACTION_CANCEL: {
                    float dx = front.getTranslationX();
                    if (Math.abs(dx) >= dp(c, 90)) {
                        String action = dx < 0 ? "حذف" : "أرشفة";
                        front.animate()
                                .translationX(dx < 0
                                        ? -frame.getWidth()
                                        : frame.getWidth())
                                .alpha(0f).setDuration(220)
                                .withEndAction(() ->
                                        frame.setVisibility(View.GONE))
                                .start();
                        m.put("state", action);
                        fire(m, action);
                    } else {
                        front.animate().translationX(0f)
                                .setDuration(180).start();
                    }
                    return true;
                }
                default: return false;
            }
        });
        front.setContentDescription(text(args[0])
                + "، بطاقة قابلة للسحب");
        SahlUI.enter(frame, parent.getChildCount());
        return frame;
    }
    public static Object swipeCardAction(Object v, Object actionObj) {
        Map<String, Object> m = handle(
                v, "بطاقة_قابلة_للسحب", "اسحب_بطاقة");
        String raw = text(actionObj).trim();
        String action = raw.equals("حذف") || raw.equals("delete")
                ? "حذف" : raw.equals("أرشفة") || raw.equals("archive")
                ? "أرشفة" : null;
        if (action == null)
            throw new RuntimeException("اسحب_بطاقة الاتجاه حذف أو أرشفة");
        m.put("state", action);
        if (v instanceof View) ((View) v).setVisibility(View.GONE);
        fire(m, action);
        return action;
    }
    public static Object swipeState(Object v) {
        return handle(v, "بطاقة_قابلة_للسحب", "حالة_سحب").get("state");
    }
    public static View quickActions(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        Object[] args = splitCb(a, cb);
        if (args.length != 1 || !(args[0] instanceof List))
            throw new RuntimeException(
                    "إجراءات_سريعة بتاخد قائمة عناصر ورد اختياري");
        List<?> items = (List<?>) args[0];
        if (items.isEmpty() || items.size() > 8)
            throw new RuntimeException(
                    "إجراءات_سريعة بتاخد قائمة من 1 لـ8 عناصر");
        Context c = parent.getContext();
        HorizontalScrollView scroll = new HorizontalScrollView(c);
        scroll.setHorizontalScrollBarEnabled(false);
        parent.addView(scroll, SahlUI.lp(parent, 10));
        Map<String, Object> m = state(scroll);
        m.put("__ui37", "إجراءات_سريعة");
        m.put("__cb", cb[0]);
        LinearLayout r = row(c);
        List<String> titles = new ArrayList<>();
        for (Object item : items) {
            String title, iconName = "apps";
            if (item instanceof Map) {
                Map<?, ?> im = (Map<?, ?>) item;
                Object t = im.containsKey("عنوان")
                        ? im.get("عنوان") : im.get("title");
                Object ic = im.containsKey("أيقونة")
                        ? im.get("أيقونة") : im.get("icon");
                title = text(t);
                if (ic != null) iconName = text(ic);
            } else title = text(item);
            if (title.isEmpty())
                throw new RuntimeException("عنصر إجراء سريع من غير عنوان");
            titles.add(title);
            LinearLayout cell = new LinearLayout(c);
            cell.setOrientation(LinearLayout.VERTICAL);
            cell.setGravity(Gravity.CENTER_HORIZONTAL);
            cell.setPadding(dp(c, 6), dp(c, 4), dp(c, 6), dp(c, 4));
            cell.setMinimumWidth(dp(c, 72));
            cell.setMinimumHeight(dp(c, 72));
            FrameLayout circle = new FrameLayout(c);
            int size = dp(c, 52);
            circle.setLayoutParams(
                    new LinearLayout.LayoutParams(size, size));
            GradientDrawable circ = new GradientDrawable();
            circ.setShape(GradientDrawable.OVAL);
            circ.setColor(SahlUI.ACCENT_SOFT);
            circ.setStroke(dp(c, 1), SahlUI.OUTLINE);
            circle.setBackground(circ);
            View ic = icon(c, iconName, 24, SahlUI.ACCENT);
            FrameLayout.LayoutParams ip =
                    new FrameLayout.LayoutParams(dp(c, 24), dp(c, 24));
            ip.gravity = Gravity.CENTER;
            circle.addView(ic, ip);
            cell.addView(circle);
            TextView t = label(c, title, 12, SahlUI.TEXT, false);
            t.setGravity(Gravity.CENTER);
            t.setPadding(0, dp(c, 6), 0, 0);
            cell.addView(t);
            cell.setContentDescription(title);
            final String chosen = title;
            cell.setOnClickListener(v -> {
                press(cell);
                fire(m, chosen);
            });
            r.addView(cell);
        }
        m.put("titles", titles);
        scroll.addView(r);
        SahlUI.enter(scroll, parent.getChildCount());
        return scroll;
    }
    @SuppressWarnings("unchecked")
    public static Object pressQuickAction(Object v, Object titleObj) {
        Map<String, Object> m = handle(
                v, "إجراءات_سريعة", "اضغط_إجراء_سريع");
        String title = text(titleObj);
        List<String> titles = (List<String>) m.get("titles");
        if (titles == null || !titles.contains(title))
            throw new RuntimeException(
                    "إجراء سريع مش موجود «" + title + "»");
        fire(m, title);
        return title;
    }
    public static View pageDots(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        Object[] args = splitCb(a, cb);
        if (args.length < 1 || args.length > 2)
            throw new RuntimeException(
                    "مؤشر_نقاط بياخد عدد وحالي ورد اختياريين");
        int count = (int) num(args[0]);
        if (count < 1 || count > 12)
            throw new RuntimeException("مؤشر_نقاط عدد النقاط من 1 لـ12");
        int current = args.length > 1 ? (int) num(args[1]) : 0;
        current = Math.max(0, Math.min(count - 1, current));
        Context c = parent.getContext();
        LinearLayout r = row(c);
        r.setGravity(Gravity.CENTER);
        r.setPadding(0, dp(c, 10), 0, dp(c, 10));
        parent.addView(r, SahlUI.lp(parent, 6));
        Map<String, Object> m = state(r);
        m.put("__ui37", "مؤشر_نقاط");
        m.put("count", (long) count);
        m.put("value", (long) current);
        m.put("__cb", cb[0]);
        List<View> dots = new ArrayList<>();
        m.put("__dots", dots);
        for (int i = 0; i < count; i++) {
            View dot = new View(c);
            dot.setContentDescription("صفحة " + (i + 1));
            final int index = i;
            dot.setOnClickListener(v -> {
                applyDots(m, index);
                setValue(m, "value", (long) index);
            });
            dots.add(dot);
            r.addView(dot);
        }
        applyDots(m, current);
        return r;
    }
    @SuppressWarnings("unchecked")
    private static void applyDots(Map<String, Object> m, int current) {
        List<View> dots = (List<View>) m.get("__dots");
        if (dots == null) return;
        for (int i = 0; i < dots.size(); i++) {
            View dot = dots.get(i);
            Context c = dot.getContext();
            boolean active = i == current;
            LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(
                    dp(c, active ? 22 : 8), dp(c, 8));
            p.setMarginStart(dp(c, 3));
            p.setMarginEnd(dp(c, 3));
            dot.setLayoutParams(p);
            dot.setBackground(SahlUI.rounded(
                    active ? SahlUI.ACCENT : SahlUI.OUTLINE, 999, c));
        }
    }
    public static Object dotsValue(Object v) {
        return handle(v, "مؤشر_نقاط", "قيمة_نقاط").get("value");
    }
    public static Object setDots(Object v, Object value) {
        Map<String, Object> m = handle(v, "مؤشر_نقاط", "عين_نقاط");
        int count = (int) num(m.get("count"));
        int current = Math.max(0,
                Math.min(count - 1, (int) num(value)));
        applyDots(m, current);
        setValue(m, "value", (long) current);
        return (long) current;
    }
    public static View suggestSearch(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        Object[] args = splitCb(a, cb);
        if (args.length != 2 || !(args[1] instanceof List))
            throw new RuntimeException(
                    "بحث_اقتراحات بياخد تلميح وقائمة اقتراحات ورد اختياري");
        Context c = parent.getContext();
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        m.put("__ui37", "بحث_اقتراحات");
        m.put("value", "");
        m.put("__cb", cb[0]);
        List<String> suggestions = new ArrayList<>();
        for (Object o : (List<?>) args[1]) suggestions.add(text(o));
        m.put("suggestions", suggestions);
        LinearLayout head = row(c);
        head.addView(icon(c, "search", 22, SahlUI.ACCENT));
        EditText input = new EditText(c);
        input.setHint(text(args[0]));
        input.setTextSize(15 * SahlUI.FONT_SCALE);
        input.setTextColor(SahlUI.TEXT);
        input.setHintTextColor(SahlUI.TEXT_DIM);
        input.setTypeface(SahlUI.font(false));
        input.setBackground(bg(c, SahlUI.SURFACE_HIGH, 16));
        input.setPadding(dp(c, 14), dp(c, 10), dp(c, 14), dp(c, 10));
        input.setMinHeight(dp(c, 52));
        input.setContentDescription(text(args[0]));
        LinearLayout.LayoutParams ip = weight();
        ip.setMarginStart(dp(c, 10));
        head.addView(input, ip);
        box.addView(head);
        LinearLayout chips = new LinearLayout(c);
        chips.setOrientation(LinearLayout.VERTICAL);
        box.addView(chips);
        m.put("__input", input);
        m.put("__chips", chips);
        m.put("__guard", false);
        input.addTextChangedListener(new TextWatcher() {
            public void beforeTextChanged(CharSequence s, int st,
                                          int n, int after) {}
            public void onTextChanged(CharSequence s, int st,
                                      int before, int n) {}
            public void afterTextChanged(Editable s) {
                if (Boolean.TRUE.equals(m.get("__guard"))) return;
                m.put("value", s.toString());
                renderSuggestions(m, s.toString());
            }
        });
        renderSuggestions(m, "");
        return box;
    }
    @SuppressWarnings("unchecked")
    private static void renderSuggestions(Map<String, Object> m,
                                          String query) {
        Object chipsObj = m.get("__chips");
        if (!(chipsObj instanceof LinearLayout)) return;
        LinearLayout chips = (LinearLayout) chipsObj;
        Context c = chips.getContext();
        chips.removeAllViews();
        List<String> suggestions =
                (List<String>) m.get("suggestions");
        if (suggestions == null) return;
        int shown = 0;
        for (String s : suggestions) {
            if (!query.isEmpty() && !s.contains(query)) continue;
            if (shown++ >= 6) break;
            Button chip = pill(c, s, false);
            LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.WRAP_CONTENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT);
            p.topMargin = dp(c, 8);
            chip.setLayoutParams(p);
            chip.setOnClickListener(v -> {
                press(chip);
                applySuggest(m, s, true);
            });
            chips.addView(chip);
        }
    }
    private static void applySuggest(Map<String, Object> m, String value,
                                     boolean notify) {
        Object inputObj = m.get("__input");
        if (inputObj instanceof EditText) {
            m.put("__guard", true);
            ((EditText) inputObj).setText(value);
            ((EditText) inputObj).setSelection(value.length());
            m.put("__guard", false);
        }
        if (notify) setValue(m, "value", value);
        else m.put("value", value);
        renderSuggestions(m, value);
    }
    public static Object suggestValue(Object v) {
        return handle(v, "بحث_اقتراحات", "قيمة_بحث_اقتراحات")
                .get("value");
    }
    public static Object setSuggest(Object v, Object value) {
        Map<String, Object> m = handle(
                v, "بحث_اقتراحات", "عين_بحث_اقتراحات");
        applySuggest(m, text(value), true);
        return text(value);
    }

    // ---------------- زجاج: شريط إجراء وعارض ويب ----------------
    public static View glassActionBar(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        Object[] args = splitCb(a, cb);
        if (args.length != 2)
            throw new RuntimeException(
                    "شريط_إجراء_زجاجي بياخد عنوان وزر ورد اختياري");
        Context c = parent.getContext();
        LinearLayout box = new LinearLayout(c);
        box.setOrientation(LinearLayout.HORIZONTAL);
        box.setGravity(Gravity.CENTER_VERTICAL);
        box.setPadding(dp(c, 16), dp(c, 12), dp(c, 12), dp(c, 12));
        GradientDrawable g = new GradientDrawable(
                GradientDrawable.Orientation.TL_BR,
                new int[]{0xE6FFFFFF, 0xBFE3EFE9});
        g.setCornerRadius(dp(c, 28));
        g.setStroke(dp(c, 1), 0x88FFFFFF);
        box.setBackground(g);
        SahlUI.softShadow(box, SahlUI.ELEVATION_HIGH);
        parent.addView(box, SahlUI.lp(parent, 12));
        Map<String, Object> m = state(box);
        m.put("__ui37", "شريط_إجراء_زجاجي");
        m.put("button", text(args[1]));
        m.put("__cb", cb[0]);
        TextView t = label(c, text(args[0]), 14.5f, SahlUI.TEXT, true);
        box.addView(t, weight());
        Button b = pill(c, text(args[1]), true);
        b.setOnClickListener(v -> {
            press(b);
            fire(m, text(args[1]));
        });
        box.addView(b);
        SahlUI.enter(box, parent.getChildCount());
        return box;
    }
    public static Object pressActionBar(Object v) {
        Map<String, Object> m = handle(
                v, "شريط_إجراء_زجاجي", "اضغط_شريط_إجراء");
        fire(m, m.get("button"));
        return m.get("button");
    }
    public static View glassWebview(ViewGroup parent, Object... a) {
        if (a.length < 1 || a.length > 2)
            throw new RuntimeException(
                    "عارض_ويب_زجاجي بياخد رابط https وارتفاع اختياري");
        String url = text(a[0]).trim();
        if (!url.startsWith("https://"))
            throw new RuntimeException(
                    "عارض_ويب_زجاجي بياخد رابط https بس");
        int heightDp = a.length > 1
                ? (int) Math.max(160, Math.min(720, num(a[1]))) : 320;
        Context c = parent.getContext();
        LinearLayout box = new LinearLayout(c);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(dp(c, 10), dp(c, 10), dp(c, 10), dp(c, 10));
        GradientDrawable g = new GradientDrawable(
                GradientDrawable.Orientation.TL_BR,
                new int[]{0xE6FFFFFF, 0xCCE3EFE9});
        g.setCornerRadius(dp(c, 28));
        g.setStroke(dp(c, 1), 0x88FFFFFF);
        box.setBackground(g);
        SahlUI.softShadow(box, SahlUI.ELEVATION_HIGH);
        parent.addView(box, SahlUI.lp(parent, 12));
        Map<String, Object> m = state(box);
        m.put("__ui37", "عارض_ويب_زجاجي");
        m.put("url", url);
        LinearLayout bar = row(c);
        Button back = pill(c, "رجوع", false);
        Button reload = pill(c, "تحديث", false);
        TextView urlTv = label(c, url, 11.5f, SahlUI.TEXT_DIM, false);
        urlTv.setSingleLine(true);
        urlTv.setPadding(dp(c, 10), 0, dp(c, 10), 0);
        bar.addView(back);
        LinearLayout.LayoutParams rp =
                new LinearLayout.LayoutParams(
                        ViewGroup.LayoutParams.WRAP_CONTENT,
                        ViewGroup.LayoutParams.WRAP_CONTENT);
        rp.setMarginStart(dp(c, 8));
        bar.addView(reload, rp);
        bar.addView(urlTv, weight());
        box.addView(bar);
        WebView web = new WebView(c);
        WebSettings settings = web.getSettings();
        settings.setJavaScriptEnabled(false);
        settings.setDomStorageEnabled(false);
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);
        settings.setMixedContentMode(
                WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(
                    WebView view, String target) {
                return target == null || !target.startsWith("https://");
            }
            @Override
            public void onPageFinished(WebView view, String target) {
                m.put("url", target);
                urlTv.setText(target);
            }
        });
        LinearLayout.LayoutParams wp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(c, heightDp));
        wp.topMargin = dp(c, 10);
        box.addView(web, wp);
        m.put("__web", web);
        back.setOnClickListener(v -> {
            press(back);
            if (web.canGoBack()) web.goBack();
        });
        reload.setOnClickListener(v -> {
            press(reload);
            web.reload();
        });
        web.loadUrl(url);
        SahlUI.enter(box, parent.getChildCount());
        return box;
    }
    public static Object glassWebState(Object v) {
        Map<String, Object> m = handle(
                v, "عارض_ويب_زجاجي", "حالة_عارض_زجاجي");
        Object web = m.get("__web");
        boolean canBack = web instanceof WebView
                && ((WebView) web).canGoBack();
        return map("رابط", m.get("url"), "حالة", "شغال",
                "يقدر_يرجع", canBack);
    }
    public static Object reloadGlassWeb(Object v) {
        Map<String, Object> m = handle(
                v, "عارض_ويب_زجاجي", "حدث_عارض_زجاجي");
        Object web = m.get("__web");
        if (web instanceof WebView) {
            ((WebView) web).reload();
            return true;
        }
        return false;
    }
    public static Object backGlassWeb(Object v) {
        Map<String, Object> m = handle(
                v, "عارض_ويب_زجاجي", "رجوع_عارض_زجاجي");
        Object web = m.get("__web");
        if (web instanceof WebView && ((WebView) web).canGoBack()) {
            ((WebView) web).goBack();
            return true;
        }
        return false;
    }
    public static Object design37Components() {
        List<String> out = new ArrayList<>();
        String[] names = {"إجراءات_سريعة", "بحث_اقتراحات",
                "بطاقة_قابلة_للسحب", "تنبيه_هادي", "تقدم_متحرك",
                "شارة_حالة", "شريط_إجراء_زجاجي", "صورة_رمزية_حالة",
                "عارض_ويب_زجاجي", "عداد_متحرك", "مؤشر_نقاط",
                "منتقي_تاريخ", "منتقي_لون", "منتقي_وقت"};
        java.util.Arrays.sort(names);
        for (String n : names) out.add(n);
        return out;
    }

    // ---------------- أندرويد: نافذة ولوحة واتجاه ----------------
    public static Object haptic() { return haptic("نقرة"); }
    public static Object haptic(Object kindObj) {
        String kind = text(kindObj).trim();
        switch (kind) {
            case "tap": kind = "نقرة"; break;
            case "success": kind = "نجاح"; break;
            case "warning": kind = "تحذير"; break;
            case "error": kind = "خطأ"; break;
            case "long": kind = "طويل"; break;
            default: break;
        }
        long duration;
        int feedback;
        long[] pattern;
        switch (kind) {
            case "نقرة": duration = 12;
                feedback = HapticFeedbackConstants.KEYBOARD_TAP;
                pattern = new long[]{0, 12}; break;
            case "نجاح": duration = 35;
                feedback = HapticFeedbackConstants.CONFIRM;
                pattern = new long[]{0, 18, 40, 28}; break;
            case "تحذير": duration = 60;
                feedback = HapticFeedbackConstants.LONG_PRESS;
                pattern = new long[]{0, 45, 60, 45}; break;
            case "خطأ": duration = 90;
                feedback = HapticFeedbackConstants.REJECT;
                pattern = new long[]{0, 60, 50, 60, 50, 60}; break;
            case "طويل": duration = 160;
                feedback = HapticFeedbackConstants.LONG_PRESS;
                pattern = new long[]{0, 160}; break;
            default: throw new RuntimeException(
                    "اهتزاز لمسي مش معروف «" + text(kindObj)
                    + "» — المتاح: نقرة، نجاح، تحذير، خطأ، طويل");
        }
        boolean done = false;
        Activity act = SahlRT.activity;
        if (act != null) {
            try {
                done = act.getWindow().getDecorView()
                        .performHapticFeedback(feedback);
            } catch (Throwable ignored) {}
            if (!kind.equals("نقرة")) {
                try {
                    Vibrator vib = (Vibrator) act.getSystemService(
                            Context.VIBRATOR_SERVICE);
                    if (vib != null && vib.hasVibrator()) {
                        vib.vibrate(VibrationEffect.createWaveform(
                                pattern, -1));
                        done = true;
                    }
                } catch (Throwable ignored) {
                    // من غير صلاحية اهتزاز: اللمسي بس، وبصدق
                }
            }
        }
        return map("نوع", kind, "مدة_ملي", duration, "منفذ", done);
    }
    private static String hexColor(int color) {
        return String.format("#%06X", color & 0xFFFFFF);
    }
    private static String orientationName(Activity act) {
        int req = act.getRequestedOrientation();
        switch (req) {
            case ActivityInfo.SCREEN_ORIENTATION_PORTRAIT:
                return "عمودي";
            case ActivityInfo.SCREEN_ORIENTATION_LANDSCAPE:
                return "أفقي";
            case ActivityInfo.SCREEN_ORIENTATION_REVERSE_PORTRAIT:
                return "عمودي_عكسي";
            case ActivityInfo.SCREEN_ORIENTATION_REVERSE_LANDSCAPE:
                return "أفقي_عكسي";
            default:
                int o = act.getResources().getConfiguration().orientation;
                return o == Configuration.ORIENTATION_LANDSCAPE
                        ? "أفقي" : "عمودي";
        }
    }
    public static Object windowState() {
        Activity act = SahlRT.activity;
        if (act == null)
            return map("متاح", false, "اتجاه", "حر",
                    "لوحة_مفاتيح", false, "لون_شريط_الحالة", "",
                    "لون_شريط_التنقل", "");
        Window w = act.getWindow();
        return map("متاح", true,
                "اتجاه", orientationName(act),
                "لوحة_مفاتيح", keyboardVisible(),
                "لون_شريط_الحالة", hexColor(w.getStatusBarColor()),
                "لون_شريط_التنقل", hexColor(w.getNavigationBarColor()),
                "سطوع", (double) w.getAttributes().screenBrightness);
    }
    public static Object windowInsets() {
        Activity act = SahlRT.activity;
        if (act == null || Build.VERSION.SDK_INT < 30)
            return map("مدعوم", false, "أعلى", 0L, "أسفل", 0L,
                    "بداية", 0L, "نهاية", 0L);
        WindowInsets insets = act.getWindow().getDecorView()
                .getRootWindowInsets();
        if (insets == null)
            return map("مدعوم", false, "أعلى", 0L, "أسفل", 0L,
                    "بداية", 0L, "نهاية", 0L);
        android.graphics.Insets bars = insets.getInsets(
                WindowInsets.Type.systemBars());
        float density = act.getResources().getDisplayMetrics().density;
        boolean rtl = act.getResources().getConfiguration()
                .getLayoutDirection() == View.LAYOUT_DIRECTION_RTL;
        long start = Math.round((rtl ? bars.right : bars.left)
                / density);
        long end = Math.round((rtl ? bars.left : bars.right)
                / density);
        return map("مدعوم", true,
                "أعلى", Math.round(bars.top / density),
                "أسفل", Math.round(bars.bottom / density),
                "بداية", start, "نهاية", end);
    }
    public static Object setStatusBarColor(Object color) {
        return setStatusBarColor(color, null);
    }
    public static Object setStatusBarColor(Object color,
                                           Object darkIcons) {
        String hex = parseColor(color);
        Activity act = SahlRT.activity;
        if (act != null) {
            Window w = act.getWindow();
            w.setStatusBarColor(Color.parseColor(hex));
            boolean dark = darkIcons instanceof Boolean
                    ? (Boolean) darkIcons : isLight(hex);
            if (Build.VERSION.SDK_INT >= 30) {
                WindowInsetsController ctl = w.getInsetsController();
                if (ctl != null) ctl.setSystemBarsAppearance(
                        dark ? WindowInsetsController
                                .APPEARANCE_LIGHT_STATUS_BARS : 0,
                        WindowInsetsController
                                .APPEARANCE_LIGHT_STATUS_BARS);
            } else {
                View decor = w.getDecorView();
                int flags = decor.getSystemUiVisibility();
                decor.setSystemUiVisibility(dark
                        ? flags | View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR
                        : flags & ~View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR);
            }
        }
        return hex;
    }
    public static Object setNavBarColor(Object color) {
        return setNavBarColor(color, null);
    }
    public static Object setNavBarColor(Object color,
                                        Object darkIcons) {
        String hex = parseColor(color);
        Activity act = SahlRT.activity;
        if (act != null) {
            Window w = act.getWindow();
            w.setNavigationBarColor(Color.parseColor(hex));
            boolean dark = darkIcons instanceof Boolean
                    ? (Boolean) darkIcons : isLight(hex);
            if (Build.VERSION.SDK_INT >= 30) {
                WindowInsetsController ctl = w.getInsetsController();
                if (ctl != null) ctl.setSystemBarsAppearance(
                        dark ? WindowInsetsController
                                .APPEARANCE_LIGHT_NAVIGATION_BARS : 0,
                        WindowInsetsController
                                .APPEARANCE_LIGHT_NAVIGATION_BARS);
            }
        }
        return hex;
    }
    private static boolean isLight(String hex) {
        int r = Integer.parseInt(hex.substring(1, 3), 16);
        int g = Integer.parseInt(hex.substring(3, 5), 16);
        int b = Integer.parseInt(hex.substring(5, 7), 16);
        return (0.299 * r + 0.587 * g + 0.114 * b) > 160;
    }
    public static Object keyboardVisible() {
        Activity act = SahlRT.activity;
        if (act == null) return false;
        View decor = act.getWindow().getDecorView();
        if (Build.VERSION.SDK_INT >= 30) {
            WindowInsets insets = decor.getRootWindowInsets();
            if (insets != null)
                return insets.isVisible(WindowInsets.Type.ime());
        }
        android.graphics.Rect rect = new android.graphics.Rect();
        decor.getWindowVisibleDisplayFrame(rect);
        int screen = decor.getRootView().getHeight();
        return screen > 0 && (screen - rect.bottom) > screen * 0.15;
    }
    public static Object hideKeyboard() {
        Activity act = SahlRT.activity;
        if (act == null) return false;
        InputMethodManager imm = (InputMethodManager)
                act.getSystemService(Context.INPUT_METHOD_SERVICE);
        View focus = act.getCurrentFocus();
        if (imm == null) return false;
        return imm.hideSoftInputFromWindow(
                (focus != null ? focus
                        : act.getWindow().getDecorView())
                        .getWindowToken(), 0);
    }
    public static Object showKeyboard() { return showKeyboard(null); }
    public static Object showKeyboard(Object viewObj) {
        Activity act = SahlRT.activity;
        if (act == null) return false;
        View target = viewObj instanceof View ? (View) viewObj
                : act.getCurrentFocus();
        if (target == null) return false;
        target.requestFocus();
        InputMethodManager imm = (InputMethodManager)
                act.getSystemService(Context.INPUT_METHOD_SERVICE);
        return imm != null && imm.showSoftInput(
                target, InputMethodManager.SHOW_IMPLICIT);
    }
    public static Object lockOrientation(Object value) {
        String name = text(value).trim();
        switch (name) {
            case "portrait": name = "عمودي"; break;
            case "landscape": name = "أفقي"; break;
            case "unspecified": name = "حر"; break;
            case "reverse_portrait": name = "عمودي_عكسي"; break;
            case "reverse_landscape": name = "أفقي_عكسي"; break;
            default: break;
        }
        int req;
        switch (name) {
            case "عمودي":
                req = ActivityInfo.SCREEN_ORIENTATION_PORTRAIT; break;
            case "أفقي":
                req = ActivityInfo.SCREEN_ORIENTATION_LANDSCAPE; break;
            case "عمودي_عكسي":
                req = ActivityInfo
                        .SCREEN_ORIENTATION_REVERSE_PORTRAIT; break;
            case "أفقي_عكسي":
                req = ActivityInfo
                        .SCREEN_ORIENTATION_REVERSE_LANDSCAPE; break;
            case "حر":
                req = ActivityInfo.SCREEN_ORIENTATION_UNSPECIFIED;
                break;
            default: throw new RuntimeException(
                    "اتجاه شاشة مش معروف «" + text(value)
                    + "» — المتاح: عمودي، أفقي، حر، عمودي_عكسي، "
                    + "أفقي_عكسي");
        }
        Activity act = SahlRT.activity;
        if (act != null) act.setRequestedOrientation(req);
        return name;
    }
    public static Object currentOrientation() {
        Activity act = SahlRT.activity;
        return act == null ? "حر" : orientationName(act);
    }
    public static Object pipAvailable() {
        Activity act = SahlRT.activity;
        return act != null && Build.VERSION.SDK_INT >= 26
                && act.getPackageManager().hasSystemFeature(
                        PackageManager.FEATURE_PICTURE_IN_PICTURE);
    }
    public static Object enterPip() {
        Activity act = SahlRT.activity;
        if (act == null || !(Boolean) pipAvailable()) return false;
        try {
            PictureInPictureParams params =
                    new PictureInPictureParams.Builder()
                            .setAspectRatio(new Rational(16, 9))
                            .build();
            return act.enterPictureInPictureMode(params);
        } catch (Throwable e) {
            // المانيفست من غير supportsPictureInPicture: غلط بصدق
            return false;
        }
    }
    public static Object openNotificationSettings() {
        Activity act = SahlRT.activity;
        if (act == null) return false;
        try {
            Intent intent = new Intent(
                    Settings.ACTION_APP_NOTIFICATION_SETTINGS);
            intent.putExtra(Settings.EXTRA_APP_PACKAGE,
                    act.getPackageName());
            act.startActivity(intent);
            return true;
        } catch (Throwable e) {
            try {
                Intent fallback = new Intent(
                        Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                        Uri.parse("package:" + act.getPackageName()));
                act.startActivity(fallback);
                return true;
            } catch (Throwable ignored) { return false; }
        }
    }
    public static Object systemDarkMode() {
        Activity act = SahlRT.activity;
        if (act == null) return false;
        int mode = act.getResources().getConfiguration().uiMode
                & Configuration.UI_MODE_NIGHT_MASK;
        return mode == Configuration.UI_MODE_NIGHT_YES;
    }
    public static Object displayMetrics() {
        Activity act = SahlRT.activity;
        if (act == null)
            return map("متاح", false, "عرض_dp", 400L,
                    "ارتفاع_dp", 800L, "كثافة", 2.0, "مقياس_خط", 1.0);
        DisplayMetrics dm = act.getResources().getDisplayMetrics();
        Configuration cfg = act.getResources().getConfiguration();
        return map("متاح", true,
                "عرض_dp", (long) cfg.screenWidthDp,
                "ارتفاع_dp", (long) cfg.screenHeightDp,
                "كثافة", (double) dm.density,
                "مقياس_خط", (double) cfg.fontScale);
    }
}
