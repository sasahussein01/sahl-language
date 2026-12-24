package com.sahl.runtime;

import android.app.Activity;
import android.content.Context;
import android.content.res.ColorStateList;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.RippleDrawable;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.animation.DecelerateInterpolator;
import android.widget.Button;
import android.widget.CheckBox;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.HorizontalScrollView;
import android.widget.LinearLayout;
import android.widget.RadioButton;
import android.widget.RadioGroup;
import android.widget.SeekBar;
import android.widget.TextView;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * موجة 15 — واجهة غنية: نماذج وتحقق، مكونات اختيار، حالات فارغة/خطأ،
 * هيكل تحميل، إحصائيات وحلقة تقدم، خط زمني، قابل للطي، معرض أفقي،
 * قائمة غنية، مؤشر خطوات، صور رمزية مكدسة، تقدم مقسم، زر عائم،
 * ترويسة صفحة، تنبيه بإجراء، حركة عناصر وانتقال صفحات، سمة مخصصة،
 * وصفات زجاج سائل، حجم/تباعد/وزن خط.
 * نفس دلالات sahl_lang/wave15_ui.py (المفسر): المقبض View وحالته في
 * tag، والنداء الراجع بيتنادى عند تغيير القيمة فعلاً.
 * حدود صادقة: هيكل التحميل نبض شفافية (مش blur)، الزر العائم فوق
 * المحتوى في إطار النشاط، والتنبيه شريط سفلي داخلي مش Snackbar مكتبة.
 */
public final class SahlUI15 {
    private SahlUI15() {}

    // ---------------- أدوات ----------------
    private static int dp(Context c, float v) { return SahlUI.dp(c, v); }

    private static String text(Object v) { return SahlRT.text(v); }

    private static double num(Object v) {
        return v instanceof Number ? SahlRT.num(v) : 0;
    }

    private static Object norm(double v) {
        return v == Math.floor(v) && Math.abs(v) < 9e15
                ? (Object) (long) v : (Object) v;
    }

    private static boolean isFn(Object v) { return v instanceof SahlRT.SahlFn; }

    /** يفصل النداء الراجع الأخير إن وجد. */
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
            if (kind.equals(m.get("__ui15"))) return m;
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

    private static List<String> options(Object v, String name) {
        if (!(v instanceof List) || ((List<?>) v).isEmpty())
            throw new RuntimeException(
                    "«" + name + "» محتاجة قائمة خيارات: [\"يومي\"، \"أسبوعي\"]");
        List<String> out = new ArrayList<>();
        for (Object o : (List<?>) v) {
            String s = text(o);
            if (out.contains(s))
                throw new RuntimeException("«" + name
                        + "» فيها خيار مكرر «" + s
                        + "» — كل خيار مرة واحدة");
            out.add(s);
        }
        return out;
    }

    private static List<String> optionsAllowEmpty(Object v, String name) {
        if (!(v instanceof List))
            throw new RuntimeException("«" + name + "» محتاجة قائمة خيارات");
        List<String> out = new ArrayList<>();
        for (Object o : (List<?>) v) out.add(text(o));
        return out;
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

    private static GradientDrawable bg(Context c, int color, float radius) {
        GradientDrawable g = SahlUI.rounded(color, radius, c);
        g.setStroke(dp(c, SahlUI.BORDER_WIDTH), SahlUI.OUTLINE);
        return g;
    }

    private static LinearLayout cardBox(ViewGroup parent, int topDp) {
        Context c = parent.getContext();
        LinearLayout box = new LinearLayout(c);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(dp(c, 16), dp(c, 14), dp(c, 16), dp(c, 16));
        box.setBackground(bg(c, SahlUI.SURFACE, SahlUI.RADIUS));
        SahlUI.softShadow(box, SahlUI.ELEVATION);
        boolean inRow = parent instanceof LinearLayout
                && ((LinearLayout) parent).getOrientation()
                        == LinearLayout.HORIZONTAL;
        if (inRow) {
            LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(
                    0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
            p.topMargin = dp(c, topDp);
            p.setMarginStart(dp(c, 4));
            p.setMarginEnd(dp(c, 4));
            parent.addView(box, p);
        } else {
            parent.addView(box, SahlUI.lp(parent, topDp));
        }
        SahlUI.enter(box, parent.getChildCount());
        return box;
    }

    private static View iconView(Context c, String name, int sizeDp,
                                 int color) {
        if (name == null || !SahlIcons.PATHS.containsKey(name)) return null;
        SahlUI.IconView v = new SahlUI.IconView(c, name, color);
        int s = dp(c, sizeDp);
        v.setLayoutParams(new LinearLayout.LayoutParams(s, s));
        v.setContentDescription(name.replace('_', ' '));
        return v;
    }

    private static Button pill(Context c, String s, boolean active) {
        Button b = new Button(c);
        b.setText(s);
        b.setAllCaps(false);
        b.setTextSize(13.5f * SahlUI.FONT_SCALE);
        b.setTypeface(SahlUI.font(active));
        b.setTextColor(active ? SahlUI.ON_ACCENT : SahlUI.TEXT_DIM);
        b.setMinHeight(dp(c, 44));
        b.setPadding(dp(c, 14), dp(c, 8), dp(c, 14), dp(c, 8));
        GradientDrawable g = SahlUI.rounded(
                active ? SahlUI.ACCENT : SahlUI.SURFACE_HIGH, 999, c);
        b.setBackground(new RippleDrawable(
                ColorStateList.valueOf(0x22000000), g, null));
        b.setContentDescription(s);
        return b;
    }

    private static void pressAnim(View v) {
        if (SahlUI.reducedMotion(v.getContext())) return;
        v.animate().scaleX(0.97f).scaleY(0.97f).setDuration(90)
                .withEndAction(() -> v.animate().scaleX(1f).scaleY(1f)
                        .setDuration(140).start()).start();
    }

    // ---------------- تحقق نموذج (نقي، نفس المفسر) ----------------
    private static String[] parseRule(String rawIn) {
        String raw = rawIn.trim();
        String name = raw, param = null;
        int i = raw.indexOf(':');
        if (i >= 0) {
            name = raw.substring(0, i).trim();
            param = raw.substring(i + 1).trim();
        }
        switch (name) {
            case "required": name = "مطلوب"; break;
            case "email": name = "بريد"; break;
            case "eg_mobile": name = "موبايل_مصري"; break;
            case "numeric": name = "رقمي"; break;
            case "integer": name = "صحيح"; break;
            case "url": name = "رابط"; break;
            case "has_digit": name = "يحتوي_رقم"; break;
            case "has_letter": name = "يحتوي_حرف"; break;
            case "min_length": name = "طول_أدنى"; break;
            case "max_length": name = "طول_أقصى"; break;
            case "min": name = "أدنى"; break;
            case "max": name = "أقصى"; break;
            default: break;
        }
        boolean known = false, needsParam = false;
        for (String k : new String[]{"مطلوب", "بريد", "موبايل_مصري", "رقمي",
                "صحيح", "رابط", "يحتوي_رقم", "يحتوي_حرف"}) {
            if (k.equals(name)) known = true;
        }
        for (String k : new String[]{"طول_أدنى", "طول_أقصى", "أدنى", "أقصى"}) {
            if (k.equals(name)) { known = true; needsParam = true; }
        }
        if (!known)
            throw new RuntimeException("قاعدة تحقق مش معروفة «" + raw
                    + "» — المتاح: مطلوب، بريد، موبايل_مصري، رقمي، صحيح، "
                    + "رابط، يحتوي_رقم، يحتوي_حرف، طول_أدنى:N، "
                    + "طول_أقصى:N، أدنى:N، أقصى:N");
        if (needsParam) {
            double v;
            try { v = Double.parseDouble(param); }
            catch (Exception e) {
                throw new RuntimeException(
                        "قاعدة «" + name + "» محتاجة رقم: «" + name + ":3»");
            }
            if ((name.equals("طول_أدنى") || name.equals("طول_أقصى"))
                    && (v < 0 || v != Math.floor(v)))
                throw new RuntimeException("قاعدة «" + name
                        + "» محتاجة عدد صحيح صفر أو أكتر: «"
                        + name + ":3»");
        } else if (param != null) {
            throw new RuntimeException("قاعدة «" + name + "» مابتاخدش معامل");
        }
        return new String[]{name, param};
    }

    /** تحقق_قيمة(قيمة، [قواعد]): "" لو سليم أو أول خطأ عربي. */
    public static Object validateValue(Object value, Object rulesObj) {
        if (!(rulesObj instanceof List))
            throw new RuntimeException("تحقق_قيمة بتاخد قائمة قواعد: "
                    + "تحقق_قيمة(قيمة، [\"مطلوب\"، \"بريد\"])");
        List<String[]> parsed = new ArrayList<>();
        for (Object r : (List<?>) rulesObj) parsed.add(parseRule(text(r)));
        String s = text(value).trim();
        for (String[] rule : parsed) {
            String name = rule[0];
            double param = rule[1] == null ? 0 : Double.parseDouble(rule[1]);
            if (name.equals("مطلوب")) {
                if (s.isEmpty()) return "الحقل ده مطلوب";
                continue;
            }
            if (s.isEmpty()) continue;
            switch (name) {
                case "بريد":
                    if (!s.matches("^[^@\\s]+@[^@\\s]+\\.[^@\\s]{2,}$"))
                        return "اكتب بريد إلكتروني سليم";
                    break;
                case "موبايل_مصري":
                    if (!s.replace(" ", "").replace("-", "")
                            .matches("^(\\+20|0020|0)?1[0125]\\d{8}$"))
                        return "اكتب رقم موبايل مصري سليم (01xxxxxxxxx)";
                    break;
                case "رقمي":
                    try { Double.parseDouble(s); }
                    catch (Exception e) { return "لازم يكون رقم"; }
                    break;
                case "صحيح":
                    try {
                        double d = Double.parseDouble(s);
                        if (d != Math.floor(d)) return "لازم يكون رقم صحيح";
                    } catch (Exception e) { return "لازم يكون رقم صحيح"; }
                    break;
                case "رابط":
                    if (!s.matches("^https?://[^\\s]+\\.[^\\s]+$"))
                        return "اكتب رابط سليم بيبدأ بـ https://";
                    break;
                case "يحتوي_رقم": {
                    boolean ok = false;
                    for (char ch : s.toCharArray())
                        if (Character.isDigit(ch)) ok = true;
                    if (!ok) return "لازم يحتوي على رقم";
                    break;
                }
                case "يحتوي_حرف": {
                    boolean ok = false;
                    for (char ch : s.toCharArray())
                        if (Character.isLetter(ch)) ok = true;
                    if (!ok) return "لازم يحتوي على حرف";
                    break;
                }
                case "طول_أدنى":
                    if (s.length() < param)
                        return "لازم يكون " + (int) param
                                + " حروف على الأقل";
                    break;
                case "طول_أقصى":
                    if (s.length() > param)
                        return "لازم يكون " + (int) param
                                + " حروف على الأكثر";
                    break;
                case "أدنى": case "أقصى": {
                    double n;
                    try { n = Double.parseDouble(s); }
                    catch (Exception e) { return "لازم يكون رقم"; }
                    if (name.equals("أدنى") && n < param)
                        return "لازم يكون " + text(norm(param))
                                + " على الأقل";
                    if (name.equals("أقصى") && n > param)
                        return "لازم يكون " + text(norm(param))
                                + " على الأكثر";
                    break;
                }
                default: break;
            }
        }
        return "";
    }

    /** تحقق_نموذج({حقل: [قيمة، [قواعد]]}): أخطاء بس. */
    public static Object validateForm(Object specObj) {
        if (!(specObj instanceof Map))
            throw new RuntimeException("تحقق_نموذج بتاخد قاموس: "
                    + "تحقق_نموذج({\"الاسم\": [قيمة، [\"مطلوب\"]]})");
        Map<String, Object> errors = new LinkedHashMap<>();
        for (Map.Entry<?, ?> e : ((Map<?, ?>) specObj).entrySet()) {
            String field = text(e.getKey());
            if (!(e.getValue() instanceof List)
                    || ((List<?>) e.getValue()).size() != 2)
                throw new RuntimeException("حقل «" + field
                        + "» في تحقق_نموذج لازم يكون [قيمة، [قواعد]]");
            List<?> entry = (List<?>) e.getValue();
            String msg = text(validateValue(entry.get(0), entry.get(1)));
            if (!msg.isEmpty()) errors.put(field, msg);
        }
        return errors;
    }

    // ---------------- وصفات زجاج + سمة مخصصة ----------------
    /** مواصفة_زجاج("فاتح"|"داكن"|"ملون"|"خفيف"): قاموس مواصفة جاهز
     *  يتركب مع زجاج_سائل/بطاقة_زجاجية. */
    public static Object glassPreset(Object nameObj) {
        String name = text(nameObj).trim();
        switch (name) {
            case "light": name = "فاتح"; break;
            case "dark": name = "داكن"; break;
            case "tinted": name = "ملون"; break;
            case "subtle": name = "خفيف"; break;
            default: break;
        }
        Map<String, Object> m = new LinkedHashMap<>();
        switch (name) {
            case "فاتح":
                m.put("شفافية", 0.55); m.put("ضبابية", 18L);
                m.put("حواف", 28L); m.put("لمعة", 0.35);
                m.put("لون", "#FFFFFF"); m.put("حركة", true);
                m.put("ضغط", true);
                return m;
            case "داكن":
                m.put("شفافية", 0.45); m.put("ضبابية", 20L);
                m.put("حواف", 28L); m.put("لمعة", 0.22);
                m.put("لون", "#1B1B19"); m.put("لون_حدود", "#FFFFFF");
                m.put("حركة", true); m.put("ضغط", true);
                return m;
            case "ملون":
                m.put("شفافية", 0.5); m.put("ضبابية", 16L);
                m.put("حواف", 32L); m.put("لمعة", 0.4);
                m.put("لون", "#E3EFE9"); m.put("لون_حدود", "#256B57");
                m.put("حركة", true); m.put("ضغط", true);
                return m;
            case "خفيف":
                m.put("شفافية", 0.75); m.put("ضبابية", 10L);
                m.put("حواف", 24L); m.put("لمعة", 0.25);
                m.put("حركة", false); m.put("ضغط", true);
                return m;
            default:
                throw new RuntimeException("وصفة زجاج مش معروفة «" + name
                        + "» — المتاح: فاتح، داكن، ملون، خفيف");
        }
    }

    private static int parseColor(String s, String key) {
        if (!s.matches("^#[0-9A-Fa-f]{6}([0-9A-Fa-f]{2})?$"))
            throw new RuntimeException(
                    "«" + key + "» لون #RRGGBB، جاله " + s);
        return Color.parseColor(s.length() == 9 ? s : "#FF" + s.substring(1));
    }

    /** سمة_مخصصة({لون_اساسي، خلفية، سطح، نص، حواف، حجم_خط...}):
     *  بتتطبق على توكنات الواجهة؛ العناصر الجديدة بتاخدها فوراً،
     *  والمرسومة قبلها بتتحدث عند إعادة بناء الصفحة. */
    public static Object customTheme(Object specObj) {
        if (!(specObj instanceof Map) || ((Map<?, ?>) specObj).isEmpty())
            throw new RuntimeException("سمة_مخصصة بتاخد قاموس: "
                    + "سمة_مخصصة({\"لون_اساسي\": \"#256B57\"، "
                    + "\"خلفية\": \"#FBFBF9\"، \"حواف\": 24})");
        Map<String, String> alias = new LinkedHashMap<>();
        String[][] keys = {
                {"لون_اساسي", "accent"}, {"خلفية", "background"},
                {"سطح", "surface"}, {"سطح_عالي", "surface_high"},
                {"نص", "text"}, {"نص_باهت", "text_dim"},
                {"حدود", "outline"}, {"أساسي_ناعم", "accent_soft"},
                {"حواف", "radius"}, {"حجم_خط", "font_scale"},
                {"مسافة_صفحة", "page_padding"}};
        for (String[] k : keys) { alias.put(k[0], k[0]); alias.put(k[1], k[0]); }
        Map<String, Object> applied = new LinkedHashMap<>();
        for (Map.Entry<?, ?> e : ((Map<?, ?>) specObj).entrySet()) {
            String ar = alias.get(text(e.getKey()).trim());
            if (ar == null)
                throw new RuntimeException("مفتاح سمة مش معروف «"
                        + text(e.getKey()) + "» — المتاح: لون_اساسي، "
                        + "خلفية، سطح، سطح_عالي، نص، نص_باهت، حدود، "
                        + "أساسي_ناعم، حواف، حجم_خط، مسافة_صفحة");
            Object v = e.getValue();
            switch (ar) {
                case "لون_اساسي":
                    SahlUI.ACCENT = parseColor(text(v).trim(), ar);
                    SahlUI.GRAD_A = SahlUI.ACCENT;
                    applied.put(ar, text(v).trim().toUpperCase());
                    break;
                case "خلفية":
                    SahlUI.BG = parseColor(text(v).trim(), ar);
                    applied.put(ar, text(v).trim().toUpperCase());
                    break;
                case "سطح":
                    SahlUI.SURFACE = parseColor(text(v).trim(), ar);
                    applied.put(ar, text(v).trim().toUpperCase());
                    break;
                case "سطح_عالي":
                    SahlUI.SURFACE_HIGH = parseColor(text(v).trim(), ar);
                    applied.put(ar, text(v).trim().toUpperCase());
                    break;
                case "نص":
                    SahlUI.TEXT = parseColor(text(v).trim(), ar);
                    applied.put(ar, text(v).trim().toUpperCase());
                    break;
                case "نص_باهت":
                    SahlUI.TEXT_DIM = parseColor(text(v).trim(), ar);
                    applied.put(ar, text(v).trim().toUpperCase());
                    break;
                case "حدود":
                    SahlUI.OUTLINE = parseColor(text(v).trim(), ar);
                    applied.put(ar, text(v).trim().toUpperCase());
                    break;
                case "أساسي_ناعم":
                    SahlUI.ACCENT_SOFT = parseColor(text(v).trim(), ar);
                    applied.put(ar, text(v).trim().toUpperCase());
                    break;
                case "حواف": case "حجم_خط": case "مسافة_صفحة": {
                    if (!(v instanceof Number))
                        throw new RuntimeException(
                                "«" + ar + "» رقم، جاله " + text(v));
                    double lo = ar.equals("حجم_خط") ? 0.8 : 0;
                    double hi = ar.equals("حجم_خط") ? 1.4 : 64;
                    double clamped = Math.max(lo, Math.min(hi, num(v)));
                    if (ar.equals("حواف")) SahlUI.RADIUS = (float) clamped;
                    else if (ar.equals("حجم_خط"))
                        SahlUI.FONT_SCALE = (float) clamped;
                    else SahlUI.PAGE_PADDING = (float) clamped;
                    applied.put(ar, norm(clamped));
                    break;
                }
                default: break;
            }
        }
        if (SahlRT.activity != null) {
            SahlRT.activity.getWindow().setStatusBarColor(SahlUI.BG);
            SahlRT.activity.getWindow().setNavigationBarColor(SahlUI.BG);
        }
        return applied;
    }

    // ---------------- نماذج ----------------
    /** حقل_موسوم("الاسم"، "اكتب اسمك"، {"مساعدة": "..."، "سري": صح}?) */
    public static LinearLayout labeledField(ViewGroup parent, Object... a) {
        if (a.length < 1 || a.length > 3)
            throw new RuntimeException(
                    "الدالة «حقل_موسوم» بتاخد 1..3 قيمة، جالها " + a.length);
        Context c = parent.getContext();
        String labelText = text(a[0]);
        String hint = a.length > 1 ? text(a[1]) : "";
        Map<?, ?> opts = a.length > 2 && a[2] instanceof Map
                ? (Map<?, ?>) a[2] : new LinkedHashMap<>();
        LinearLayout box = new LinearLayout(c);
        box.setOrientation(LinearLayout.VERTICAL);
        parent.addView(box, SahlUI.lp(parent, 14));
        TextView lab = label(c, labelText, 13.5f, SahlUI.TEXT, true);
        box.addView(lab);
        EditText e = new EditText(c);
        e.setHint(hint);
        e.setContentDescription(labelText);
        e.setTextSize(15 * SahlUI.FONT_SCALE);
        e.setTextColor(SahlUI.TEXT);
        e.setHintTextColor(SahlUI.TEXT_DIM);
        e.setTypeface(SahlUI.font(false));
        e.setPadding(dp(c, 18), dp(c, 14), dp(c, 18), dp(c, 14));
        e.setBackground(bg(c, SahlUI.SURFACE_HIGH, 16));
        Object initial = opts.containsKey("قيمة") ? opts.get("قيمة")
                : opts.get("value");
        if (initial != null) e.setText(text(initial));
        if (Boolean.TRUE.equals(opts.get("سري"))
                || Boolean.TRUE.equals(opts.get("secret"))) {
            e.setInputType(InputType.TYPE_CLASS_TEXT
                    | InputType.TYPE_TEXT_VARIATION_PASSWORD);
            e.setTransformationMethod(
                    android.text.method.PasswordTransformationMethod
                            .getInstance());
        }
        LinearLayout.LayoutParams ep = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT);
        ep.topMargin = dp(c, 8);
        box.addView(e, ep);
        Object helper = opts.containsKey("مساعدة") ? opts.get("مساعدة")
                : opts.get("helper");
        TextView help = label(c, helper == null ? "" : text(helper), 12,
                SahlUI.TEXT_DIM, false);
        help.setPadding(dp(c, 6), dp(c, 6), dp(c, 6), 0);
        help.setVisibility(helper == null || text(helper).isEmpty()
                ? View.GONE : View.VISIBLE);
        box.addView(help);
        TextView err = label(c, "", 12.5f, 0xFFB3261E, true);
        err.setPadding(dp(c, 6), dp(c, 6), dp(c, 6), 0);
        err.setVisibility(View.GONE);
        box.addView(err);
        Map<String, Object> m = state(box);
        m.put("__ui15", "حقل_موسوم");
        m.put("input", e); m.put("errorView", err); m.put("helpView", help);
        m.put("error", "");
        SahlUI.enter(box, parent.getChildCount());
        return box;
    }

    public static Object labeledValue(Object view) {
        Map<String, Object> m = handle(view, "حقل_موسوم", "قيمة_حقل_موسوم");
        return ((EditText) m.get("input")).getText().toString();
    }

    public static Object setLabeledValue(Object view, Object value) {
        Map<String, Object> m = handle(view, "حقل_موسوم", "عين_قيمة_موسوم");
        EditText e = (EditText) m.get("input");
        e.post(() -> e.setText(text(value)));
        return text(value);
    }

    public static Object setFieldError(Object view, Object message) {
        Map<String, Object> m = handle(view, "حقل_موسوم", "عين_خطأ_حقل");
        String msg = text(message);
        m.put("error", msg);
        TextView err = (TextView) m.get("errorView");
        EditText e = (EditText) m.get("input");
        err.post(() -> {
            err.setText(msg);
            err.setVisibility(msg.isEmpty() ? View.GONE : View.VISIBLE);
            GradientDrawable g = bg(e.getContext(), SahlUI.SURFACE_HIGH, 16);
            if (!msg.isEmpty()) {
                g.setStroke(dp(e.getContext(), 1.5f), 0xFFB3261E);
                SahlUI.animate(e, "اهتزاز");
            }
            e.setBackground(g);
            e.setError(msg.isEmpty() ? null : msg);
        });
        return msg;
    }

    public static Object clearFieldError(Object view) {
        return setFieldError(view, "");
    }

    public static Object fieldError(Object view) {
        return handle(view, "حقل_موسوم", "خطأ_حقل").get("error");
    }

    /** اختيار_مقسم([خيارات]، مختار؟، دالة؟): مقسم Material هادي. */
    public static LinearLayout segmented(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        a = splitCb(a, cb);
        if (a.length < 1 || a.length > 2)
            throw new RuntimeException(
                    "الدالة «اختيار_مقسم» بتاخد 1..2 قيمة، جالها " + a.length);
        Context c = parent.getContext();
        List<String> opts = options(a[0], "اختيار_مقسم");
        String sel = a.length > 1 ? text(a[1]) : opts.get(0);
        if (!opts.contains(sel))
            throw new RuntimeException("«" + sel
                    + "» مش من خيارات اختيار_مقسم: " + String.join("، ", opts));
        LinearLayout bar = new LinearLayout(c);
        bar.setOrientation(LinearLayout.HORIZONTAL);
        bar.setPadding(dp(c, 4), dp(c, 4), dp(c, 4), dp(c, 4));
        bar.setBackground(bg(c, SahlUI.SURFACE_HIGH, 999));
        parent.addView(bar, SahlUI.lp(parent, 14));
        Map<String, Object> m = state(bar);
        m.put("__ui15", "اختيار_مقسم");
        m.put("options", opts); m.put("value", sel); m.put("__cb", cb[0]);
        List<Button> buttons = new ArrayList<>();
        m.put("buttons", buttons);
        for (String opt : opts) {
            Button b = pill(c, opt, opt.equals(sel));
            LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(
                    0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
            p.setMarginStart(dp(c, 2)); p.setMarginEnd(dp(c, 2));
            bar.addView(b, p);
            buttons.add(b);
            b.setOnClickListener(v -> { pressAnim(v); setSegmented(bar, opt); });
        }
        SahlUI.enter(bar, parent.getChildCount());
        return bar;
    }

    public static Object segmentedValue(Object view) {
        return handle(view, "اختيار_مقسم", "قيمة_مقسم").get("value");
    }

    @SuppressWarnings("unchecked")
    public static Object setSegmented(Object view, Object value) {
        Map<String, Object> m = handle(view, "اختيار_مقسم", "عين_مقسم");
        List<String> opts = (List<String>) m.get("options");
        String sel = text(value);
        if (!opts.contains(sel))
            throw new RuntimeException("«" + sel + "» مش من الخيارات: "
                    + String.join("، ", opts));
        boolean changed = !sel.equals(m.get("value"));
        m.put("value", sel);
        List<Button> buttons = (List<Button>) m.get("buttons");
        if (buttons != null) {
            for (int i = 0; i < buttons.size(); i++) {
                Button b = buttons.get(i);
                boolean active = opts.get(i).equals(sel);
                b.post(() -> {
                    b.setTextColor(active ? SahlUI.ON_ACCENT : SahlUI.TEXT_DIM);
                    b.setTypeface(SahlUI.font(active));
                    b.setBackground(SahlUI.rounded(active ? SahlUI.ACCENT
                            : SahlUI.SURFACE_HIGH, 999, b.getContext()));
                });
            }
        }
        if (changed) fire(m, sel);
        return sel;
    }

    /** تقييم_نجوم(قيمة؟، أقصى؟، دالة؟) */
    public static LinearLayout rating(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        a = splitCb(a, cb);
        if (a.length > 2)
            throw new RuntimeException(
                    "الدالة «تقييم_نجوم» بتاخد 0..2 قيمة، جالها " + a.length);
        Context c = parent.getContext();
        int maximum = a.length > 1 ? (int) num(a[1]) : 5;
        if (maximum < 1 || maximum > 10)
            throw new RuntimeException("تقييم_نجوم أقصاها من 1 لـ10");
        int value = a.length > 0 ? (int) num(a[0]) : 0;
        value = Math.max(0, Math.min(maximum, value));
        LinearLayout row = new LinearLayout(c);
        row.setOrientation(LinearLayout.HORIZONTAL);
        row.setGravity(Gravity.CENTER_VERTICAL);
        parent.addView(row, SahlUI.lp(parent, 12));
        Map<String, Object> m = state(row);
        m.put("__ui15", "تقييم_نجوم");
        m.put("value", (long) value); m.put("max", (long) maximum);
        m.put("__cb", cb[0]);
        List<View> stars = new ArrayList<>();
        m.put("stars", stars);
        for (int i = 1; i <= maximum; i++) {
            final int star = i;
            View v = iconView(c, "star", 34,
                    i <= value ? 0xFFF2B544 : SahlUI.OUTLINE);
            if (v == null) v = label(c, "★", 28, SahlUI.ACCENT, true);
            v.setContentDescription("تقييم " + i + " من " + maximum);
            v.setPadding(dp(c, 4), dp(c, 6), dp(c, 4), dp(c, 6));
            v.setOnClickListener(x -> { pressAnim(x); setRating(row, star); });
            row.addView(v);
            stars.add(v);
        }
        TextView summary = label(c, value + "/" + maximum, 13,
                SahlUI.TEXT_DIM, true);
        summary.setPadding(dp(c, 10), 0, dp(c, 10), 0);
        row.addView(summary);
        m.put("summary", summary);
        SahlUI.enter(row, parent.getChildCount());
        return row;
    }

    public static Object ratingValue(Object view) {
        return handle(view, "تقييم_نجوم", "قيمة_تقييم").get("value");
    }

    @SuppressWarnings("unchecked")
    public static Object setRating(Object view, Object value) {
        Map<String, Object> m = handle(view, "تقييم_نجوم", "عين_تقييم");
        int maximum = (int) num(m.get("max"));
        int v = Math.max(0, Math.min(maximum, (int) num(value)));
        boolean changed = v != (int) num(m.get("value"));
        m.put("value", (long) v);
        List<View> stars = (List<View>) m.get("stars");
        if (stars != null && view instanceof View) {
            Context c = ((View) view).getContext();
            for (int i = 0; i < stars.size(); i++) {
                View old = stars.get(i);
                View fresh = iconView(c, "star", 34,
                        i < v ? 0xFFF2B544 : SahlUI.OUTLINE);
                if (fresh != null && old.getParent() instanceof ViewGroup) {
                    ViewGroup p = (ViewGroup) old.getParent();
                    int idx = p.indexOfChild(old);
                    fresh.setContentDescription(old.getContentDescription());
                    fresh.setPadding(dp(c, 4), dp(c, 6), dp(c, 4), dp(c, 6));
                    final int star = i + 1;
                    fresh.setOnClickListener(x -> {
                        pressAnim(x); setRating(view, star);
                    });
                    p.removeViewAt(idx);
                    p.addView(fresh, idx);
                    stars.set(i, fresh);
                }
            }
            TextView summary = (TextView) m.get("summary");
            if (summary != null)
                summary.post(() -> summary.setText(v + "/" + maximum));
        }
        if (changed) fire(m, (long) v);
        return (long) v;
    }

    /** عداد_كمية(قيمة؟، أدنى؟، أقصى؟، دالة؟) */
    public static LinearLayout stepper(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        a = splitCb(a, cb);
        if (a.length > 3)
            throw new RuntimeException(
                    "الدالة «عداد_كمية» بتاخد 0..3 قيمة، جالها " + a.length);
        Context c = parent.getContext();
        double lo = a.length > 1 ? num(a[1]) : 0;
        double hi = a.length > 2 ? num(a[2]) : 99;
        if (hi < lo)
            throw new RuntimeException("عداد_كمية: الأقصى أصغر من الأدنى");
        double value = Math.max(lo, Math.min(hi,
                a.length > 0 ? num(a[0]) : 1));
        LinearLayout row = new LinearLayout(c);
        row.setOrientation(LinearLayout.HORIZONTAL);
        row.setGravity(Gravity.CENTER_VERTICAL);
        row.setPadding(dp(c, 6), dp(c, 6), dp(c, 6), dp(c, 6));
        row.setBackground(bg(c, SahlUI.SURFACE, 999));
        SahlUI.softShadow(row, SahlUI.ELEVATION_LOW);
        parent.addView(row, SahlUI.lp(parent, 14));
        Map<String, Object> m = state(row);
        m.put("__ui15", "عداد_كمية");
        m.put("value", norm(value)); m.put("min", norm(lo));
        m.put("max", norm(hi)); m.put("__cb", cb[0]);
        Button minus = pill(c, "−", false);
        minus.setContentDescription("نقص الكمية");
        TextView amount = label(c, text(norm(value)), 17, SahlUI.TEXT, true);
        amount.setGravity(Gravity.CENTER);
        amount.setMinWidth(dp(c, 56));
        Button plus = pill(c, "+", true);
        plus.setContentDescription("زود الكمية");
        row.addView(minus, new LinearLayout.LayoutParams(
                dp(c, 52), ViewGroup.LayoutParams.WRAP_CONTENT));
        row.addView(amount, new LinearLayout.LayoutParams(
                0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        row.addView(plus, new LinearLayout.LayoutParams(
                dp(c, 52), ViewGroup.LayoutParams.WRAP_CONTENT));
        m.put("amount", amount);
        minus.setOnClickListener(v -> {
            pressAnim(v);
            setStepper(row, num(m.get("value")) - 1);
        });
        plus.setOnClickListener(v -> {
            pressAnim(v);
            setStepper(row, num(m.get("value")) + 1);
        });
        SahlUI.enter(row, parent.getChildCount());
        return row;
    }

    public static Object stepperValue(Object view) {
        return handle(view, "عداد_كمية", "قيمة_كمية").get("value");
    }

    public static Object setStepper(Object view, Object value) {
        Map<String, Object> m = handle(view, "عداد_كمية", "عين_كمية");
        double v = Math.max(num(m.get("min")),
                Math.min(num(m.get("max")), num(value)));
        boolean changed = v != num(m.get("value"));
        m.put("value", norm(v));
        TextView amount = (TextView) m.get("amount");
        if (amount != null) amount.post(() -> amount.setText(text(norm(v))));
        if (changed) fire(m, norm(v));
        return norm(v);
    }

    /** منزلق("السطوع"، أدنى؟، أقصى؟، قيمة؟، دالة؟) */
    public static LinearLayout slider(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        a = splitCb(a, cb);
        if (a.length < 1 || a.length > 4)
            throw new RuntimeException(
                    "الدالة «منزلق» بتاخد 1..4 قيمة، جالها " + a.length);
        Context c = parent.getContext();
        String labelText = text(a[0]);
        double lo = a.length > 1 ? num(a[1]) : 0;
        double hi = a.length > 2 ? num(a[2]) : 100;
        if (hi <= lo)
            throw new RuntimeException("منزلق: الأقصى لازم يكون أكبر من الأدنى");
        double value = Math.max(lo, Math.min(hi,
                a.length > 3 ? num(a[3]) : lo));
        LinearLayout box = cardBox(parent, 14);
        LinearLayout head = new LinearLayout(c);
        head.setOrientation(LinearLayout.HORIZONTAL);
        head.setGravity(Gravity.CENTER_VERTICAL);
        TextView lab = label(c, labelText, 14, SahlUI.TEXT, true);
        TextView val = label(c, text(norm(value)), 14, SahlUI.ACCENT, true);
        val.setGravity(Gravity.END);
        head.addView(lab, new LinearLayout.LayoutParams(
                0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        head.addView(val);
        box.addView(head);
        SeekBar bar = new SeekBar(c);
        bar.setMax(1000);
        bar.setProgress((int) Math.round((value - lo) / (hi - lo) * 1000));
        bar.setContentDescription(labelText);
        bar.setProgressTintList(ColorStateList.valueOf(SahlUI.ACCENT));
        bar.setThumbTintList(ColorStateList.valueOf(SahlUI.ACCENT));
        LinearLayout.LayoutParams bp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(c, 48));
        bp.topMargin = dp(c, 6);
        box.addView(bar, bp);
        Map<String, Object> m = state(box);
        m.put("__ui15", "منزلق");
        m.put("value", norm(value)); m.put("min", norm(lo));
        m.put("max", norm(hi)); m.put("__cb", cb[0]);
        m.put("bar", bar); m.put("valView", val);
        bar.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
            @Override public void onProgressChanged(SeekBar sb, int p,
                                                    boolean fromUser) {
                if (!fromUser) return;
                double v = lo + (hi - lo) * p / 1000.0;
                v = Math.round(v);
                boolean changed = v != num(m.get("value"));
                m.put("value", norm(v));
                val.setText(text(norm(v)));
                if (changed) fire(m, norm(v));
            }
            @Override public void onStartTrackingTouch(SeekBar sb) {}
            @Override public void onStopTrackingTouch(SeekBar sb) {}
        });
        return box;
    }

    public static Object sliderValue(Object view) {
        return handle(view, "منزلق", "قيمة_منزلق").get("value");
    }

    public static Object setSlider(Object view, Object value) {
        Map<String, Object> m = handle(view, "منزلق", "عين_منزلق");
        double lo = num(m.get("min")), hi = num(m.get("max"));
        double v = Math.max(lo, Math.min(hi, num(value)));
        boolean changed = v != num(m.get("value"));
        m.put("value", norm(v));
        SeekBar bar = (SeekBar) m.get("bar");
        TextView val = (TextView) m.get("valView");
        if (bar != null) bar.post(() -> {
            bar.setProgress((int) Math.round((v - lo) / (hi - lo) * 1000));
            if (val != null) val.setText(text(norm(v)));
        });
        if (changed) fire(m, norm(v));
        return norm(v);
    }

    /** مربع_اختيار("أوافق"، صح؟، دالة؟) */
    public static CheckBox checkbox(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        a = splitCb(a, cb);
        if (a.length < 1 || a.length > 2)
            throw new RuntimeException(
                    "الدالة «مربع_اختيار» بتاخد 1..2 قيمة، جالها " + a.length);
        Context c = parent.getContext();
        CheckBox box = new CheckBox(c);
        box.setText(text(a[0]));
        box.setContentDescription(text(a[0]));
        box.setTextSize(15 * SahlUI.FONT_SCALE);
        box.setTextColor(SahlUI.TEXT);
        box.setTypeface(SahlUI.font(false));
        box.setMinHeight(dp(c, 52));
        box.setPadding(dp(c, 10), dp(c, 10), dp(c, 10), dp(c, 10));
        box.setButtonTintList(ColorStateList.valueOf(SahlUI.ACCENT));
        boolean checked = a.length > 1 && SahlRT.truthy(a[1]);
        box.setChecked(checked);
        parent.addView(box, SahlUI.lp(parent, 10));
        Map<String, Object> m = state(box);
        m.put("__ui15", "مربع_اختيار");
        m.put("value", checked); m.put("__cb", cb[0]);
        box.setOnCheckedChangeListener((b, isChecked) -> {
            boolean changed = isChecked != Boolean.TRUE.equals(m.get("value"));
            m.put("value", isChecked);
            if (changed) fire(m, isChecked);
        });
        SahlUI.enter(box, parent.getChildCount());
        return box;
    }

    public static Object checkboxValue(Object view) {
        return handle(view, "مربع_اختيار", "قيمة_مربع").get("value");
    }

    public static Object setCheckbox(Object view, Object value) {
        Map<String, Object> m = handle(view, "مربع_اختيار", "عين_مربع");
        boolean v = SahlRT.truthy(value);
        boolean changed = v != Boolean.TRUE.equals(m.get("value"));
        m.put("value", v);
        if (view instanceof CheckBox) {
            CheckBox box = (CheckBox) view;
            // من غير إطلاق المستمع مرتين: الحالة اتحدثت فوق
            box.post(() -> box.setChecked(v));
        }
        if (changed) fire(m, v);
        return v;
    }

    /** اختيار_واحد([خيارات]، مختار؟، دالة؟) */
    public static RadioGroup radioGroup(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        a = splitCb(a, cb);
        if (a.length < 1 || a.length > 2)
            throw new RuntimeException(
                    "الدالة «اختيار_واحد» بتاخد 1..2 قيمة، جالها " + a.length);
        Context c = parent.getContext();
        List<String> opts = options(a[0], "اختيار_واحد");
        String sel = a.length > 1 ? text(a[1]) : opts.get(0);
        if (!opts.contains(sel))
            throw new RuntimeException("«" + sel
                    + "» مش من خيارات اختيار_واحد: " + String.join("، ", opts));
        RadioGroup group = new RadioGroup(c);
        group.setOrientation(LinearLayout.VERTICAL);
        group.setPadding(dp(c, 8), dp(c, 6), dp(c, 8), dp(c, 6));
        group.setBackground(bg(c, SahlUI.SURFACE, SahlUI.RADIUS));
        SahlUI.softShadow(group, SahlUI.ELEVATION_LOW);
        parent.addView(group, SahlUI.lp(parent, 14));
        Map<String, Object> m = state(group);
        m.put("__ui15", "اختيار_واحد");
        m.put("options", opts); m.put("value", sel); m.put("__cb", cb[0]);
        List<RadioButton> buttons = new ArrayList<>();
        m.put("buttons", buttons);
        for (String opt : opts) {
            RadioButton rb = new RadioButton(c);
            rb.setText(opt);
            rb.setContentDescription(opt);
            rb.setTextSize(15 * SahlUI.FONT_SCALE);
            rb.setTextColor(SahlUI.TEXT);
            rb.setTypeface(SahlUI.font(false));
            rb.setMinHeight(dp(c, 52));
            rb.setButtonTintList(ColorStateList.valueOf(SahlUI.ACCENT));
            rb.setChecked(opt.equals(sel));
            group.addView(rb);
            buttons.add(rb);
            rb.setOnClickListener(v -> setRadio(group, opt));
        }
        SahlUI.enter(group, parent.getChildCount());
        return group;
    }

    public static Object radioValue(Object view) {
        return handle(view, "اختيار_واحد", "قيمة_اختيار").get("value");
    }

    @SuppressWarnings("unchecked")
    public static Object setRadio(Object view, Object value) {
        Map<String, Object> m = handle(view, "اختيار_واحد", "عين_اختيار");
        List<String> opts = (List<String>) m.get("options");
        String sel = text(value);
        if (!opts.contains(sel))
            throw new RuntimeException("«" + sel + "» مش من الخيارات: "
                    + String.join("، ", opts));
        boolean changed = !sel.equals(m.get("value"));
        m.put("value", sel);
        List<RadioButton> buttons = (List<RadioButton>) m.get("buttons");
        if (buttons != null) {
            for (int i = 0; i < buttons.size(); i++) {
                RadioButton rb = buttons.get(i);
                boolean on = opts.get(i).equals(sel);
                rb.post(() -> rb.setChecked(on));
            }
        }
        if (changed) fire(m, sel);
        return sel;
    }

    /** قائمة_منسدلة("المدينة"، [خيارات]، مختار؟، دالة؟) */
    public static LinearLayout dropdown(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        a = splitCb(a, cb);
        if (a.length < 2 || a.length > 3)
            throw new RuntimeException(
                    "الدالة «قائمة_منسدلة» بتاخد 2..3 قيمة، جالها " + a.length);
        Context c = parent.getContext();
        String labelText = text(a[0]);
        List<String> opts = options(a[1], "قائمة_منسدلة");
        String sel = a.length > 2 ? text(a[2]) : opts.get(0);
        if (!opts.contains(sel))
            throw new RuntimeException("«" + sel
                    + "» مش من خيارات قائمة_منسدلة: "
                    + String.join("، ", opts));
        LinearLayout box = new LinearLayout(c);
        box.setOrientation(LinearLayout.VERTICAL);
        parent.addView(box, SahlUI.lp(parent, 14));
        box.addView(label(c, labelText, 13.5f, SahlUI.TEXT, true));
        Button field = new Button(c);
        field.setAllCaps(false);
        field.setText(sel);
        field.setContentDescription(labelText + ": " + sel);
        field.setTextSize(15 * SahlUI.FONT_SCALE);
        field.setTypeface(SahlUI.font(false));
        field.setTextColor(SahlUI.TEXT);
        field.setGravity(Gravity.CENTER_VERTICAL | Gravity.START);
        field.setMinHeight(dp(c, 56));
        field.setPadding(dp(c, 18), dp(c, 12), dp(c, 18), dp(c, 12));
        field.setBackground(bg(c, SahlUI.SURFACE_HIGH, 16));
        LinearLayout.LayoutParams fp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT);
        fp.topMargin = dp(c, 8);
        box.addView(field, fp);
        Map<String, Object> m = state(box);
        m.put("__ui15", "قائمة_منسدلة");
        m.put("label", labelText); m.put("options", opts);
        m.put("value", sel); m.put("__cb", cb[0]); m.put("field", field);
        field.setOnClickListener(v -> {
            pressAnim(v);
            Activity act = SahlRT.activity;
            if (act == null) return;
            String[] items = opts.toArray(new String[0]);
            new android.app.AlertDialog.Builder(act)
                    .setTitle(labelText)
                    .setItems(items, (d, which) ->
                            setDropdown(box, items[which]))
                    .show();
        });
        SahlUI.enter(box, parent.getChildCount());
        return box;
    }

    public static Object dropdownValue(Object view) {
        return handle(view, "قائمة_منسدلة", "قيمة_منسدلة").get("value");
    }

    @SuppressWarnings("unchecked")
    public static Object setDropdown(Object view, Object value) {
        Map<String, Object> m = handle(view, "قائمة_منسدلة", "عين_منسدلة");
        List<String> opts = (List<String>) m.get("options");
        String sel = text(value);
        if (!opts.contains(sel))
            throw new RuntimeException("«" + sel + "» مش من الخيارات: "
                    + String.join("، ", opts));
        boolean changed = !sel.equals(m.get("value"));
        m.put("value", sel);
        Button field = (Button) m.get("field");
        if (field != null) field.post(() -> {
            field.setText(sel);
            field.setContentDescription(m.get("label") + ": " + sel);
        });
        if (changed) fire(m, sel);
        return sel;
    }

    /** رقائق_اختيار([خيارات]، [مختار]؟، دالة؟): اختيار متعدد. */
    public static LinearLayout multiChips(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        a = splitCb(a, cb);
        if (a.length < 1 || a.length > 2)
            throw new RuntimeException(
                    "الدالة «رقائق_اختيار» بتاخد 1..2 قيمة، جالها " + a.length);
        Context c = parent.getContext();
        List<String> opts = options(a[0], "رقائق_اختيار");
        List<String> sel = a.length > 1
                ? optionsAllowEmpty(a[1], "رقائق_اختيار")
                : new ArrayList<>();
        for (String s : sel) {
            if (!opts.contains(s))
                throw new RuntimeException(
                        "«" + s + "» مش من خيارات رقائق_اختيار");
        }
        HorizontalScrollView scroll = new HorizontalScrollView(c);
        scroll.setHorizontalScrollBarEnabled(false);
        LinearLayout row = new LinearLayout(c);
        row.setOrientation(LinearLayout.HORIZONTAL);
        row.setPadding(dp(c, 2), dp(c, 4), dp(c, 2), dp(c, 4));
        scroll.addView(row);
        parent.addView(scroll, SahlUI.lp(parent, 12));
        // المقبض هو الصف نفسه عشان حالته وزرايره في مكان واحد
        Map<String, Object> m = state(row);
        m.put("__ui15", "رقائق_اختيار");
        m.put("options", opts);
        m.put("value", new ArrayList<>(sel));
        m.put("__cb", cb[0]);
        List<Button> buttons = new ArrayList<>();
        m.put("buttons", buttons);
        for (String opt : opts) {
            Button b = pill(c, opt, sel.contains(opt));
            LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.WRAP_CONTENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT);
            p.setMarginEnd(dp(c, 8));
            row.addView(b, p);
            buttons.add(b);
            b.setOnClickListener(v -> {
                pressAnim(v);
                @SuppressWarnings("unchecked")
                List<String> cur = new ArrayList<>(
                        (List<String>) m.get("value"));
                if (cur.contains(opt)) cur.remove(opt); else cur.add(opt);
                // ترتيب ثابت بترتيب الخيارات
                List<String> ordered = new ArrayList<>();
                for (String o : opts) if (cur.contains(o)) ordered.add(o);
                setChips(row, ordered);
            });
        }
        SahlUI.enter(scroll, parent.getChildCount());
        return row;
    }

    @SuppressWarnings("unchecked")
    public static Object chipsValue(Object view) {
        Map<String, Object> m = handle(view, "رقائق_اختيار", "قيمة_رقائق");
        return new ArrayList<>((List<String>) m.get("value"));
    }

    @SuppressWarnings("unchecked")
    public static Object setChips(Object view, Object value) {
        Map<String, Object> m = handle(view, "رقائق_اختيار", "عين_رقائق");
        List<String> opts = (List<String>) m.get("options");
        List<String> sel = optionsAllowEmpty(value, "عين_رقائق");
        for (String s : sel) {
            if (!opts.contains(s))
                throw new RuntimeException(
                        "«" + s + "» مش من خيارات رقائق_اختيار");
        }
        boolean changed = !sel.equals(m.get("value"));
        m.put("value", new ArrayList<>(sel));
        List<Button> buttons = (List<Button>) m.get("buttons");
        if (buttons != null) {
            for (int i = 0; i < buttons.size(); i++) {
                Button b = buttons.get(i);
                boolean active = sel.contains(opts.get(i));
                b.post(() -> {
                    b.setTextColor(active ? SahlUI.ON_ACCENT : SahlUI.TEXT_DIM);
                    b.setTypeface(SahlUI.font(active));
                    b.setBackground(SahlUI.rounded(active ? SahlUI.ACCENT
                            : SahlUI.SURFACE_HIGH, 999, b.getContext()));
                });
            }
        }
        if (changed) fire(m, new ArrayList<>(sel));
        return new ArrayList<>(sel);
    }

    // ---------------- حالات وعرض ----------------
    private static LinearLayout stateBox(ViewGroup parent, String icon,
                                         String title, String desc,
                                         String action, Object cb,
                                         boolean error) {
        Context c = parent.getContext();
        LinearLayout box = cardBox(parent, 16);
        box.setGravity(Gravity.CENTER_HORIZONTAL);
        box.setPadding(dp(c, 24), dp(c, 28), dp(c, 24), dp(c, 28));
        View ic = iconView(c, icon, 52,
                error ? 0xFFB3261E : SahlUI.ACCENT);
        if (ic != null) {
            LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(
                    dp(c, 52), dp(c, 52));
            p.gravity = Gravity.CENTER_HORIZONTAL;
            box.addView(ic, p);
        }
        TextView t = label(c, title, 17, SahlUI.TEXT, true);
        t.setGravity(Gravity.CENTER);
        LinearLayout.LayoutParams tp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT);
        tp.topMargin = dp(c, 14);
        box.addView(t, tp);
        if (desc != null && !desc.isEmpty()) {
            TextView d = label(c, desc, 14, SahlUI.TEXT_DIM, false);
            d.setGravity(Gravity.CENTER);
            LinearLayout.LayoutParams dp2 = new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT);
            dp2.topMargin = dp(c, 8);
            box.addView(d, dp2);
        }
        if (action != null && !action.isEmpty()) {
            Button b = pill(c, action, true);
            LinearLayout.LayoutParams bp = new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.WRAP_CONTENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT);
            bp.gravity = Gravity.CENTER_HORIZONTAL;
            bp.topMargin = dp(c, 18);
            box.addView(b, bp);
            b.setOnClickListener(v -> {
                pressAnim(v);
                if (cb != null) {
                    try { SahlRT.callFn(cb); }
                    catch (Throwable e) {
                        SahlRT.print("خطأ: " + e.getMessage());
                    }
                }
            });
        }
        return box;
    }

    /** حالة_فارغة("search"، "مفيش نتائج"، "وصف"؟، "إجراء"؟، دالة؟) */
    public static LinearLayout emptyState(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        a = splitCb(a, cb);
        if (a.length < 2 || a.length > 4)
            throw new RuntimeException(
                    "الدالة «حالة_فارغة» بتاخد 2..4 قيمة، جالها " + a.length);
        LinearLayout box = stateBox(parent, text(a[0]), text(a[1]),
                a.length > 2 ? text(a[2]) : "",
                a.length > 3 ? text(a[3]) : "", cb[0], false);
        state(box).put("__ui15", "حالة_فارغة");
        return box;
    }

    /** حالة_خطأ("حصلت مشكلة"، "وصف"؟، "حاول تاني"؟، دالة؟) */
    public static LinearLayout errorState(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        a = splitCb(a, cb);
        if (a.length < 1 || a.length > 3)
            throw new RuntimeException(
                    "الدالة «حالة_خطأ» بتاخد 1..3 قيمة، جالها " + a.length);
        LinearLayout box = stateBox(parent, "info", text(a[0]),
                a.length > 1 ? text(a[1]) : "",
                a.length > 2 ? text(a[2]) : "حاول تاني", cb[0], true);
        state(box).put("__ui15", "حالة_خطأ");
        return box;
    }

    /** هيكل_تحميل(سطور؟): نبض شفافية هادي (مش blur) بيقف مع تقليل الحركة. */
    public static LinearLayout skeleton(ViewGroup parent, Object... a) {
        if (a.length > 1)
            throw new RuntimeException(
                    "الدالة «هيكل_تحميل» بتاخد 0..1 قيمة، جالها " + a.length);
        Context c = parent.getContext();
        int lines = a.length > 0 ? (int) num(a[0]) : 3;
        lines = Math.max(1, Math.min(8, lines));
        LinearLayout box = cardBox(parent, 16);
        box.setContentDescription("جاري التحميل");
        float[] widths = {0.55f, 1f, 0.85f, 0.7f, 1f, 0.6f, 0.9f, 0.75f};
        List<View> bars = new ArrayList<>();
        for (int i = 0; i < lines; i++) {
            View bar = new View(c);
            bar.setBackground(SahlUI.rounded(SahlUI.SURFACE_HIGH, 8, c));
            bar.setImportantForAccessibility(
                    View.IMPORTANT_FOR_ACCESSIBILITY_NO);
            LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(
                    0, dp(c, i == 0 ? 22 : 14), widths[i]);
            if (i > 0) p.topMargin = dp(c, 12);
            // عرض نسبي: وزن مع فراغ مرن جنبه
            LinearLayout lineRow = new LinearLayout(c);
            lineRow.setOrientation(LinearLayout.HORIZONTAL);
            lineRow.addView(bar, p);
            View rest = new View(c);
            lineRow.addView(rest, new LinearLayout.LayoutParams(
                    0, 1, 1f - widths[i]));
            box.addView(lineRow);
            bars.add(bar);
        }
        state(box).put("__ui15", "هيكل_تحميل");
        if (!SahlUI.reducedMotion(c)) {
            android.animation.ObjectAnimator anim =
                    android.animation.ObjectAnimator.ofFloat(
                            box, "alpha", 1f, 0.45f);
            anim.setDuration(750);
            anim.setRepeatMode(android.animation.ValueAnimator.REVERSE);
            anim.setRepeatCount(android.animation.ValueAnimator.INFINITE);
            anim.start();
            box.addOnAttachStateChangeListener(
                    new View.OnAttachStateChangeListener() {
                        @Override public void onViewAttachedToWindow(View v) {}
                        @Override public void onViewDetachedFromWindow(View v) {
                            anim.cancel();
                        }
                    });
        }
        return box;
    }

    /** بطاقة_إحصائية("المبيعات"، "١٢٬٤٠٠"، "+8٪"؟، "bolt"؟) */
    public static LinearLayout statCard(ViewGroup parent, Object... a) {
        if (a.length < 2 || a.length > 4)
            throw new RuntimeException(
                    "الدالة «بطاقة_إحصائية» بتاخد 2..4 قيمة، جالها "
                            + a.length);
        Context c = parent.getContext();
        LinearLayout box = cardBox(parent, 14);
        LinearLayout head = new LinearLayout(c);
        head.setOrientation(LinearLayout.HORIZONTAL);
        head.setGravity(Gravity.CENTER_VERTICAL);
        View ic = a.length > 3 ? iconView(c, text(a[3]), 22, SahlUI.ACCENT)
                : null;
        if (ic != null) {
            LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(
                    dp(c, 22), dp(c, 22));
            p.setMarginEnd(dp(c, 8));
            head.addView(ic, p);
        }
        head.addView(label(c, text(a[0]), 13, SahlUI.TEXT_DIM, true));
        box.addView(head);
        TextView value = label(c, text(a[1]), 26, SahlUI.TEXT, true);
        LinearLayout.LayoutParams vp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT);
        vp.topMargin = dp(c, 8);
        box.addView(value, vp);
        if (a.length > 2 && !text(a[2]).isEmpty()) {
            String delta = text(a[2]);
            boolean up = !delta.trim().startsWith("-")
                    && !delta.trim().startsWith("−");
            TextView d = label(c, delta, 13,
                    up ? SahlUI.ACCENT : 0xFFB3261E, true);
            d.setPadding(dp(c, 10), dp(c, 4), dp(c, 10), dp(c, 4));
            d.setBackground(SahlUI.rounded(
                    up ? SahlUI.ACCENT_SOFT : 0xFFF9DEDC, 999, c));
            LinearLayout.LayoutParams dp3 = new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.WRAP_CONTENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT);
            dp3.topMargin = dp(c, 10);
            box.addView(d, dp3);
        }
        state(box).put("__ui15", "بطاقة_إحصائية");
        return box;
    }

    /** حلقة تقدم مرسومة فعلياً بقوس ونسبة في النص. */
    public static class RingView extends View {
        float percent;
        String caption = "";
        RingView(Context c, float percent, String caption) {
            super(c);
            this.percent = percent;
            this.caption = caption == null ? "" : caption;
        }
        @Override protected void onDraw(Canvas canvas) {
            super.onDraw(canvas);
            float size = Math.min(getWidth(), getHeight());
            float stroke = SahlUI.dp(getContext(), 12);
            RectF rect = new RectF((getWidth() - size) / 2f + stroke / 2,
                    (getHeight() - size) / 2f + stroke / 2,
                    (getWidth() + size) / 2f - stroke / 2,
                    (getHeight() + size) / 2f - stroke / 2);
            Paint track = new Paint(Paint.ANTI_ALIAS_FLAG);
            track.setStyle(Paint.Style.STROKE);
            track.setStrokeWidth(stroke);
            track.setStrokeCap(Paint.Cap.ROUND);
            track.setColor(SahlUI.SURFACE_HIGH);
            canvas.drawArc(rect, 0, 360, false, track);
            Paint arc = new Paint(Paint.ANTI_ALIAS_FLAG);
            arc.setStyle(Paint.Style.STROKE);
            arc.setStrokeWidth(stroke);
            arc.setStrokeCap(Paint.Cap.ROUND);
            arc.setColor(SahlUI.ACCENT);
            canvas.drawArc(rect, -90, 360f * percent / 100f, false, arc);
            Paint tp = new Paint(Paint.ANTI_ALIAS_FLAG);
            tp.setColor(SahlUI.TEXT);
            tp.setTypeface(SahlUI.font(true));
            tp.setTextAlign(Paint.Align.CENTER);
            tp.setTextSize(SahlUI.dp(getContext(), 24) * SahlUI.FONT_SCALE);
            String pct = text(norm(percent)) + "٪";
            canvas.drawText(pct, getWidth() / 2f,
                    getHeight() / 2f + tp.getTextSize() / 3f
                            - (caption.isEmpty() ? 0
                                    : SahlUI.dp(getContext(), 10)), tp);
            if (!caption.isEmpty()) {
                Paint cp = new Paint(Paint.ANTI_ALIAS_FLAG);
                cp.setColor(SahlUI.TEXT_DIM);
                cp.setTypeface(SahlUI.font(false));
                cp.setTextAlign(Paint.Align.CENTER);
                cp.setTextSize(SahlUI.dp(getContext(), 12)
                        * SahlUI.FONT_SCALE);
                canvas.drawText(caption, getWidth() / 2f,
                        getHeight() / 2f + SahlUI.dp(getContext(), 22), cp);
            }
        }
    }

    /** حلقة_تقدم(72، "هدف اليوم"؟) */
    public static RingView progressRing(ViewGroup parent, Object... a) {
        if (a.length < 1 || a.length > 2)
            throw new RuntimeException(
                    "الدالة «حلقة_تقدم» بتاخد 1..2 قيمة، جالها " + a.length);
        Context c = parent.getContext();
        double pct = Math.max(0, Math.min(100, num(a[0])));
        String caption = a.length > 1 ? text(a[1]) : "";
        RingView ring = new RingView(c, (float) pct, caption);
        ring.setContentDescription("تقدم " + text(norm(pct)) + "٪"
                + (caption.isEmpty() ? "" : " " + caption));
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(
                dp(c, 150), dp(c, 150));
        p.gravity = Gravity.CENTER_HORIZONTAL;
        p.topMargin = dp(c, 16);
        parent.addView(ring, p);
        Map<String, Object> m = state(ring);
        m.put("__ui15", "حلقة_تقدم");
        m.put("value", norm(pct));
        SahlUI.enter(ring, parent.getChildCount());
        return ring;
    }

    public static Object setProgressRing(Object view, Object value) {
        Map<String, Object> m = handle(view, "حلقة_تقدم", "عين_حلقة_تقدم");
        double pct = Math.max(0, Math.min(100, num(value)));
        m.put("value", norm(pct));
        if (view instanceof RingView) {
            RingView ring = (RingView) view;
            ring.post(() -> {
                if (SahlUI.reducedMotion(ring.getContext())) {
                    ring.percent = (float) pct;
                    ring.invalidate();
                    return;
                }
                android.animation.ValueAnimator anim =
                        android.animation.ValueAnimator.ofFloat(
                                ring.percent, (float) pct);
                anim.setDuration(450);
                anim.setInterpolator(new DecelerateInterpolator());
                anim.addUpdateListener(x -> {
                    ring.percent = (Float) x.getAnimatedValue();
                    ring.invalidate();
                });
                anim.start();
                ring.setContentDescription(
                        "تقدم " + text(norm(pct)) + "٪");
            });
        }
        return norm(pct);
    }

    private static List<Map<String, Object>> items(Object v, String name) {
        if (!(v instanceof List))
            throw new RuntimeException("«" + name + "» محتاجة قائمة عناصر");
        List<Map<String, Object>> out = new ArrayList<>();
        for (Object o : (List<?>) v) {
            Map<String, Object> item = new LinkedHashMap<>();
            if (o instanceof Map) {
                for (Map.Entry<?, ?> e : ((Map<?, ?>) o).entrySet())
                    item.put(text(e.getKey()), e.getValue());
            } else {
                item.put("عنوان", text(o));
            }
            out.add(item);
        }
        return out;
    }

    private static String itemText(Map<String, Object> item, String... keys) {
        for (String k : keys) {
            Object v = item.get(k);
            if (v != null && !text(v).isEmpty()) return text(v);
        }
        return "";
    }

    /** خط_زمني([{عنوان، وصف، وقت، أيقونة؟}...]) */
    public static LinearLayout timeline(ViewGroup parent, Object... a) {
        if (a.length != 1)
            throw new RuntimeException(
                    "الدالة «خط_زمني» بتاخد 1 قيمة، جالها " + a.length);
        Context c = parent.getContext();
        List<Map<String, Object>> events = items(a[0], "خط_زمني");
        LinearLayout box = cardBox(parent, 16);
        for (int i = 0; i < events.size(); i++) {
            Map<String, Object> ev = events.get(i);
            LinearLayout row = new LinearLayout(c);
            row.setOrientation(LinearLayout.HORIZONTAL);
            // عمود النقطة والخط
            LinearLayout rail = new LinearLayout(c);
            rail.setOrientation(LinearLayout.VERTICAL);
            rail.setGravity(Gravity.CENTER_HORIZONTAL);
            View dot = new View(c);
            GradientDrawable dotBg = new GradientDrawable();
            dotBg.setShape(GradientDrawable.OVAL);
            dotBg.setColor(i == 0 ? SahlUI.ACCENT : SahlUI.ACCENT_SOFT);
            dotBg.setStroke(dp(c, 2), SahlUI.ACCENT);
            dot.setBackground(dotBg);
            rail.addView(dot, new LinearLayout.LayoutParams(
                    dp(c, 14), dp(c, 14)));
            if (i < events.size() - 1) {
                View line = new View(c);
                line.setBackgroundColor(SahlUI.OUTLINE);
                LinearLayout.LayoutParams lp2 = new LinearLayout.LayoutParams(
                        dp(c, 2), 0, 1f);
                lp2.topMargin = dp(c, 4);
                lp2.bottomMargin = dp(c, 4);
                rail.addView(line, lp2);
            }
            LinearLayout.LayoutParams railP = new LinearLayout.LayoutParams(
                    dp(c, 28), ViewGroup.LayoutParams.MATCH_PARENT);
            row.addView(rail, railP);
            LinearLayout col = new LinearLayout(c);
            col.setOrientation(LinearLayout.VERTICAL);
            String time = itemText(ev, "وقت", "time");
            if (!time.isEmpty())
                col.addView(label(c, time, 12, SahlUI.ACCENT, true));
            col.addView(label(c, itemText(ev, "عنوان", "title"), 15,
                    SahlUI.TEXT, true));
            String desc = itemText(ev, "وصف", "desc", "description");
            if (!desc.isEmpty())
                col.addView(label(c, desc, 13.5f, SahlUI.TEXT_DIM, false));
            LinearLayout.LayoutParams colP = new LinearLayout.LayoutParams(
                    0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
            colP.bottomMargin = dp(c, i < events.size() - 1 ? 20 : 2);
            row.addView(col, colP);
            box.addView(row);
        }
        state(box).put("__ui15", "خط_زمني");
        return box;
    }

    /** قابل_للطي("العنوان"، "النص"، مفتوح؟) */
    public static LinearLayout accordion(ViewGroup parent, Object... a) {
        if (a.length < 2 || a.length > 3)
            throw new RuntimeException(
                    "الدالة «قابل_للطي» بتاخد 2..3 قيمة، جالها " + a.length);
        Context c = parent.getContext();
        LinearLayout box = cardBox(parent, 12);
        LinearLayout head = new LinearLayout(c);
        head.setOrientation(LinearLayout.HORIZONTAL);
        head.setGravity(Gravity.CENTER_VERTICAL);
        head.setMinimumHeight(dp(c, 48));
        TextView t = label(c, text(a[0]), 15, SahlUI.TEXT, true);
        head.addView(t, new LinearLayout.LayoutParams(
                0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        TextView chevron = label(c, "⌄", 20, SahlUI.TEXT_DIM, true);
        head.addView(chevron);
        box.addView(head);
        TextView body = label(c, text(a[1]), 14, SahlUI.TEXT_DIM, false);
        LinearLayout.LayoutParams bp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT);
        bp.topMargin = dp(c, 10);
        box.addView(body, bp);
        boolean open = a.length > 2 && SahlRT.truthy(a[2]);
        body.setVisibility(open ? View.VISIBLE : View.GONE);
        chevron.setRotation(open ? 180 : 0);
        head.setContentDescription(text(a[0]));
        head.setOnClickListener(v -> {
            boolean show = body.getVisibility() != View.VISIBLE;
            body.setVisibility(show ? View.VISIBLE : View.GONE);
            if (show) SahlUI.animate(body, "ظهور");
            chevron.animate().rotation(show ? 180 : 0)
                    .setDuration(SahlUI.reducedMotion(c) ? 0 : 220).start();
        });
        Map<String, Object> m = state(box);
        m.put("__ui15", "قابل_للطي");
        return box;
    }

    /** معرض_أفقي([{عنوان، وصف، أيقونة}...]): بطاقات تمرير أفقي. */
    public static HorizontalScrollView carousel(ViewGroup parent,
                                                Object... a) {
        if (a.length != 1)
            throw new RuntimeException(
                    "الدالة «معرض_أفقي» بتاخد 1 قيمة، جالها " + a.length);
        Context c = parent.getContext();
        List<Map<String, Object>> cards = items(a[0], "معرض_أفقي");
        HorizontalScrollView scroll = new HorizontalScrollView(c);
        scroll.setHorizontalScrollBarEnabled(false);
        LinearLayout row = new LinearLayout(c);
        row.setOrientation(LinearLayout.HORIZONTAL);
        row.setPadding(dp(c, 2), dp(c, 6), dp(c, 2), dp(c, 10));
        scroll.addView(row);
        parent.addView(scroll, SahlUI.lp(parent, 12));
        for (Map<String, Object> item : cards) {
            LinearLayout card = new LinearLayout(c);
            card.setOrientation(LinearLayout.VERTICAL);
            card.setPadding(dp(c, 18), dp(c, 18), dp(c, 18), dp(c, 18));
            // تدرج هادي من توكنات التصميم
            GradientDrawable g = new GradientDrawable(
                    GradientDrawable.Orientation.TL_BR,
                    new int[]{SahlUI.ACCENT_SOFT, SahlUI.SURFACE});
            g.setCornerRadius(dp(c, SahlUI.RADIUS_LG));
            g.setStroke(dp(c, SahlUI.BORDER_WIDTH), SahlUI.OUTLINE);
            card.setBackground(g);
            SahlUI.softShadow(card, SahlUI.ELEVATION);
            View ic = iconView(c, itemText(item, "أيقونة", "icon"), 30,
                    SahlUI.ACCENT);
            if (ic != null) card.addView(ic);
            TextView t = label(c, itemText(item, "عنوان", "title"), 16,
                    SahlUI.TEXT, true);
            LinearLayout.LayoutParams tp = new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT);
            tp.topMargin = dp(c, 12);
            card.addView(t, tp);
            String desc = itemText(item, "وصف", "desc");
            if (!desc.isEmpty()) {
                TextView d = label(c, desc, 13.5f, SahlUI.TEXT_DIM, false);
                LinearLayout.LayoutParams dp4 = new LinearLayout.LayoutParams(
                        ViewGroup.LayoutParams.MATCH_PARENT,
                        ViewGroup.LayoutParams.WRAP_CONTENT);
                dp4.topMargin = dp(c, 6);
                card.addView(d, dp4);
            }
            LinearLayout.LayoutParams cp = new LinearLayout.LayoutParams(
                    dp(c, 220), ViewGroup.LayoutParams.WRAP_CONTENT);
            cp.setMarginEnd(dp(c, 14));
            row.addView(card, cp);
        }
        state(row).put("__ui15", "معرض_أفقي");
        SahlUI.enter(scroll, parent.getChildCount());
        return scroll;
    }

    /** قائمة_غنية([{عنوان، وصف، أيقونة، شارة}...]، دالة(عنصر، موضع)؟) */
    public static LinearLayout richList(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        a = splitCb(a, cb);
        if (a.length != 1)
            throw new RuntimeException(
                    "الدالة «قائمة_غنية» بتاخد 1 قيمة، جالها " + a.length);
        Context c = parent.getContext();
        LinearLayout box = new LinearLayout(c);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setBackground(bg(c, SahlUI.SURFACE, SahlUI.RADIUS));
        SahlUI.softShadow(box, SahlUI.ELEVATION);
        parent.addView(box, SahlUI.lp(parent, 14));
        Map<String, Object> m = state(box);
        m.put("__ui15", "قائمة_غنية");
        m.put("__cb", cb[0]);
        fillRichList(box, items(a[0], "قائمة_غنية"));
        SahlUI.enter(box, parent.getChildCount());
        return box;
    }

    private static void fillRichList(LinearLayout box,
                                     List<Map<String, Object>> rows) {
        Context c = box.getContext();
        box.removeAllViews();
        Map<String, Object> m = state(box);
        m.put("items", rows);
        Object cb = m.get("__cb");
        for (int i = 0; i < rows.size(); i++) {
            final int pos = i;
            Map<String, Object> item = rows.get(i);
            LinearLayout row = new LinearLayout(c);
            row.setOrientation(LinearLayout.HORIZONTAL);
            row.setGravity(Gravity.CENTER_VERTICAL);
            row.setMinimumHeight(dp(c, 64));
            row.setPadding(dp(c, 16), dp(c, 12), dp(c, 16), dp(c, 12));
            String title = itemText(item, "عنوان", "title");
            row.setContentDescription(title);
            View ic = iconView(c, itemText(item, "أيقونة", "icon"), 24,
                    SahlUI.ACCENT);
            if (ic != null) {
                LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(
                        dp(c, 40), dp(c, 40));
                p.setMarginEnd(dp(c, 12));
                LinearLayout chip = new LinearLayout(c);
                chip.setGravity(Gravity.CENTER);
                chip.setBackground(SahlUI.rounded(SahlUI.ACCENT_SOFT, 14, c));
                chip.addView(ic, new LinearLayout.LayoutParams(
                        dp(c, 24), dp(c, 24)));
                row.addView(chip, p);
            }
            LinearLayout col = new LinearLayout(c);
            col.setOrientation(LinearLayout.VERTICAL);
            col.addView(label(c, title, 15, SahlUI.TEXT, true));
            String desc = itemText(item, "وصف", "desc");
            if (!desc.isEmpty())
                col.addView(label(c, desc, 13, SahlUI.TEXT_DIM, false));
            row.addView(col, new LinearLayout.LayoutParams(
                    0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
            String badge = itemText(item, "شارة", "badge", "قيمة", "value");
            if (!badge.isEmpty()) {
                TextView b = label(c, badge, 12.5f, SahlUI.ACCENT, true);
                b.setPadding(dp(c, 10), dp(c, 4), dp(c, 10), dp(c, 4));
                b.setBackground(SahlUI.rounded(SahlUI.ACCENT_SOFT, 999, c));
                row.addView(b);
            }
            if (cb != null) {
                row.setBackground(new RippleDrawable(
                        ColorStateList.valueOf(0x14000000), null, null));
                row.setOnClickListener(v -> {
                    pressAnim(v);
                    try { SahlRT.callFn(cb, item, (long) pos); }
                    catch (Throwable e) {
                        SahlRT.print("خطأ: " + e.getMessage());
                    }
                });
            }
            box.addView(row);
            if (i < rows.size() - 1) {
                View divider = new View(c);
                divider.setBackgroundColor(SahlUI.OUTLINE);
                LinearLayout.LayoutParams dp5 = new LinearLayout.LayoutParams(
                        ViewGroup.LayoutParams.MATCH_PARENT, dp(c, 1));
                dp5.setMarginStart(dp(c, 68));
                box.addView(divider, dp5);
            }
        }
        if (rows.isEmpty()) {
            TextView empty = label(c, "مفيش عناصر لسه", 14,
                    SahlUI.TEXT_DIM, false);
            empty.setGravity(Gravity.CENTER);
            empty.setPadding(dp(c, 16), dp(c, 24), dp(c, 16), dp(c, 24));
            box.addView(empty);
        }
    }

    public static Object updateRichList(Object view, Object itemsObj) {
        Map<String, Object> m = handle(view, "قائمة_غنية", "حدث_قائمة_غنية");
        List<Map<String, Object>> rows = items(itemsObj, "حدث_قائمة_غنية");
        if (view instanceof LinearLayout) {
            LinearLayout box = (LinearLayout) view;
            box.post(() -> fillRichList(box, rows));
        }
        return (long) rows.size();
    }

    /** عنوان_قسم("الأحدث"، "الكل"؟، دالة؟) */
    public static LinearLayout sectionHeader(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        a = splitCb(a, cb);
        if (a.length < 1 || a.length > 2)
            throw new RuntimeException(
                    "الدالة «عنوان_قسم» بتاخد 1..2 قيمة، جالها " + a.length);
        Context c = parent.getContext();
        LinearLayout row = new LinearLayout(c);
        row.setOrientation(LinearLayout.HORIZONTAL);
        row.setGravity(Gravity.CENTER_VERTICAL);
        parent.addView(row, SahlUI.lp(parent, 20));
        TextView t = label(c, text(a[0]), 17, SahlUI.TEXT, true);
        SahlUI.accessibilityHeading(t);
        row.addView(t, new LinearLayout.LayoutParams(
                0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        if (a.length > 1 && !text(a[1]).isEmpty()) {
            Button action = pill(c, text(a[1]), false);
            row.addView(action);
            action.setOnClickListener(v -> {
                pressAnim(v);
                if (cb[0] != null) {
                    try { SahlRT.callFn(cb[0]); }
                    catch (Throwable e) {
                        SahlRT.print("خطأ: " + e.getMessage());
                    }
                }
            });
        }
        state(row).put("__ui15", "عنوان_قسم");
        SahlUI.enter(row, parent.getChildCount());
        return row;
    }

    /** مؤشر_خطوات([خطوات]، الحالية) */
    public static LinearLayout stepIndicator(ViewGroup parent, Object... a) {
        if (a.length != 2)
            throw new RuntimeException(
                    "الدالة «مؤشر_خطوات» بتاخد 2 قيمة، جالها " + a.length);
        Context c = parent.getContext();
        List<String> steps = options(a[0], "مؤشر_خطوات");
        int cur = Math.max(0, Math.min(steps.size() - 1, (int) num(a[1])));
        LinearLayout box = new LinearLayout(c);
        box.setOrientation(LinearLayout.VERTICAL);
        parent.addView(box, SahlUI.lp(parent, 16));
        LinearLayout dots = new LinearLayout(c);
        dots.setOrientation(LinearLayout.HORIZONTAL);
        dots.setGravity(Gravity.CENTER_VERTICAL);
        for (int i = 0; i < steps.size(); i++) {
            TextView dot = label(c, i < cur ? "✓" : String.valueOf(i + 1),
                    13, i <= cur ? SahlUI.ON_ACCENT : SahlUI.TEXT_DIM, true);
            dot.setGravity(Gravity.CENTER);
            GradientDrawable g = new GradientDrawable();
            g.setShape(GradientDrawable.OVAL);
            g.setColor(i <= cur ? SahlUI.ACCENT : SahlUI.SURFACE_HIGH);
            dot.setBackground(g);
            dot.setContentDescription(steps.get(i));
            dots.addView(dot, new LinearLayout.LayoutParams(
                    dp(c, 34), dp(c, 34)));
            if (i < steps.size() - 1) {
                View line = new View(c);
                line.setBackgroundColor(
                        i < cur ? SahlUI.ACCENT : SahlUI.OUTLINE);
                LinearLayout.LayoutParams lp3 = new LinearLayout.LayoutParams(
                        0, dp(c, 3), 1f);
                lp3.setMarginStart(dp(c, 6));
                lp3.setMarginEnd(dp(c, 6));
                dots.addView(line, lp3);
            }
        }
        box.addView(dots);
        TextView caption = label(c, steps.get(cur) + " — خطوة " + (cur + 1)
                + " من " + steps.size(), 13, SahlUI.TEXT_DIM, true);
        LinearLayout.LayoutParams cp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT);
        cp.topMargin = dp(c, 10);
        box.addView(caption, cp);
        Map<String, Object> m = state(box);
        m.put("__ui15", "مؤشر_خطوات");
        m.put("value", (long) cur);
        SahlUI.enter(box, parent.getChildCount());
        return box;
    }

    /** مجموعة_صور_رمزية([أسماء]): دوائر حروف متداخلة + «+N». */
    public static LinearLayout avatarStack(ViewGroup parent, Object... a) {
        if (a.length != 1)
            throw new RuntimeException(
                    "الدالة «مجموعة_صور_رمزية» بتاخد 1 قيمة، جالها "
                            + a.length);
        Context c = parent.getContext();
        List<String> names = optionsAllowEmpty(a[0], "مجموعة_صور_رمزية");
        FrameLayout stack = new FrameLayout(c);
        parent.addView(stack, SahlUI.lp(parent, 12));
        int shown = Math.min(names.size(), 5);
        int[] palette = {SahlUI.ACCENT, 0xFF4E8A74, 0xFF7FB894,
                0xFF3E7C66, 0xFF5B8C7B};
        for (int i = 0; i < shown; i++) {
            String name = names.get(i);
            TextView av = label(c, name.isEmpty() ? "؟"
                    : name.substring(0, 1), 16, Color.WHITE, true);
            av.setGravity(Gravity.CENTER);
            av.setContentDescription(name);
            GradientDrawable g = new GradientDrawable();
            g.setShape(GradientDrawable.OVAL);
            g.setColor(palette[i % palette.length]);
            g.setStroke(dp(c, 2), SahlUI.BG);
            av.setBackground(g);
            FrameLayout.LayoutParams p = new FrameLayout.LayoutParams(
                    dp(c, 44), dp(c, 44));
            p.setMarginStart(dp(c, i * 32));
            stack.addView(av, p);
        }
        if (names.size() > shown) {
            TextView more = label(c, "+" + (names.size() - shown), 13,
                    SahlUI.TEXT_DIM, true);
            more.setGravity(Gravity.CENTER);
            GradientDrawable g = new GradientDrawable();
            g.setShape(GradientDrawable.OVAL);
            g.setColor(SahlUI.SURFACE_HIGH);
            g.setStroke(dp(c, 2), SahlUI.BG);
            more.setBackground(g);
            FrameLayout.LayoutParams p = new FrameLayout.LayoutParams(
                    dp(c, 44), dp(c, 44));
            p.setMarginStart(dp(c, shown * 32));
            stack.addView(more, p);
        }
        // المقبض FrameLayout جوه LinearLayout للتوافق مع نوع الإرجاع
        LinearLayout wrap = new LinearLayout(c);
        wrap.setOrientation(LinearLayout.HORIZONTAL);
        parent.removeView(stack);
        wrap.addView(stack, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, dp(c, 44)));
        parent.addView(wrap, SahlUI.lp(parent, 0));
        state(wrap).put("__ui15", "مجموعة_صور_رمزية");
        SahlUI.enter(wrap, parent.getChildCount());
        return wrap;
    }

    /** تقدم_مقسم([نسب]): أجزاء تقدم جنب بعض (قصص/خطوات). */
    public static LinearLayout segmentedProgress(ViewGroup parent,
                                                 Object... a) {
        if (a.length != 1 || !(a[0] instanceof List)
                || ((List<?>) a[0]).isEmpty())
            throw new RuntimeException("تقدم_مقسم محتاج قائمة نسب");
        Context c = parent.getContext();
        LinearLayout row = new LinearLayout(c);
        row.setOrientation(LinearLayout.HORIZONTAL);
        parent.addView(row, SahlUI.lp(parent, 14));
        for (Object o : (List<?>) a[0]) {
            double pct = Math.max(0, Math.min(100, num(o)));
            FrameLayout seg = new FrameLayout(c);
            seg.setBackground(SahlUI.rounded(SahlUI.SURFACE_HIGH, 999, c));
            View fill = new View(c);
            fill.setBackground(SahlUI.rounded(SahlUI.ACCENT, 999, c));
            seg.addView(fill, new FrameLayout.LayoutParams(0,
                    ViewGroup.LayoutParams.MATCH_PARENT));
            LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(
                    0, dp(c, 8), 1f);
            p.setMarginEnd(dp(c, 6));
            row.addView(seg, p);
            seg.post(() -> {
                FrameLayout.LayoutParams fp = new FrameLayout.LayoutParams(
                        (int) (seg.getWidth() * pct / 100.0),
                        ViewGroup.LayoutParams.MATCH_PARENT);
                fill.setLayoutParams(fp);
            });
            seg.setContentDescription("تقدم " + text(norm(pct)) + "٪");
        }
        state(row).put("__ui15", "تقدم_مقسم");
        SahlUI.enter(row, parent.getChildCount());
        return row;
    }

    // ---------------- تنقل وحركة وخطوط ----------------
    /** ترويسة_صفحة("أهلا"، "وصف"؟، "home"؟): ترويسة متدرجة هادية. */
    public static LinearLayout pageHeader(ViewGroup parent, Object... a) {
        if (a.length < 1 || a.length > 3)
            throw new RuntimeException(
                    "الدالة «ترويسة_صفحة» بتاخد 1..3 قيمة، جالها " + a.length);
        Context c = parent.getContext();
        LinearLayout box = new LinearLayout(c);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(dp(c, 22), dp(c, 24), dp(c, 22), dp(c, 24));
        GradientDrawable g = new GradientDrawable(
                GradientDrawable.Orientation.TL_BR,
                new int[]{SahlUI.GRAD_A, SahlUI.GRAD_B, SahlUI.GRAD_C});
        g.setCornerRadius(dp(c, SahlUI.RADIUS_XL));
        box.setBackground(g);
        SahlUI.softShadow(box, SahlUI.ELEVATION_HIGH);
        parent.addView(box, SahlUI.lp(parent, 8));
        View ic = a.length > 2
                ? iconView(c, text(a[2]), 34, Color.WHITE) : null;
        if (ic != null) box.addView(ic);
        TextView t = label(c, text(a[0]), 24, Color.WHITE, true);
        SahlUI.accessibilityHeading(t);
        LinearLayout.LayoutParams tp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT);
        tp.topMargin = dp(c, ic != null ? 14 : 0);
        box.addView(t, tp);
        if (a.length > 1 && !text(a[1]).isEmpty()) {
            TextView d = label(c, text(a[1]), 14.5f, 0xE6FFFFFF, false);
            LinearLayout.LayoutParams dp6 = new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT);
            dp6.topMargin = dp(c, 8);
            box.addView(d, dp6);
        }
        state(box).put("__ui15", "ترويسة_صفحة");
        SahlUI.enter(box, parent.getChildCount());
        return box;
    }

    /** زر_عائم("add"، "جديد"؟، دالة؟): فوق المحتوى أسفل الشاشة. */
    public static Button fab(ViewGroup parent, Object... a) {
        Object[] cb = new Object[1];
        a = splitCb(a, cb);
        if (a.length < 1 || a.length > 2)
            throw new RuntimeException(
                    "الدالة «زر_عائم» بتاخد 1..2 قيمة، جالها " + a.length);
        Context c = parent.getContext();
        String icon = text(a[0]);
        String labelText = a.length > 1 ? text(a[1]) : "";
        Button b = new Button(c);
        b.setAllCaps(false);
        b.setText(labelText);
        b.setContentDescription(labelText.isEmpty() ? icon : labelText);
        b.setTextSize(14.5f * SahlUI.FONT_SCALE);
        b.setTypeface(SahlUI.font(true));
        b.setTextColor(SahlUI.ON_ACCENT);
        b.setMinHeight(dp(c, 56));
        b.setMinWidth(dp(c, labelText.isEmpty() ? 56 : 64));
        b.setPadding(dp(c, 20), dp(c, 14), dp(c, 20), dp(c, 14));
        GradientDrawable g = SahlUI.rounded(SahlUI.ACCENT, 999, c);
        b.setBackground(new RippleDrawable(
                ColorStateList.valueOf(0x33FFFFFF), g, null));
        SahlUI.softShadow(b, SahlUI.ELEVATION_HIGH);
        if (SahlIcons.PATHS.containsKey(icon)) {
            SahlUI.IconDrawable d = new SahlUI.IconDrawable(
                    icon, SahlUI.ON_ACCENT);
            int s = dp(c, 24);
            d.setBounds(0, 0, s, s);
            b.setCompoundDrawablesRelative(d, null, null, null);
            b.setCompoundDrawablePadding(dp(c, 10));
        }
        b.setOnClickListener(v -> {
            pressAnim(v);
            if (cb[0] != null) {
                try { SahlRT.callFn(cb[0]); }
                catch (Throwable e) { SahlRT.print("خطأ: " + e.getMessage()); }
            }
        });
        state(b).put("__ui15", "زر_عائم");
        Activity act = SahlRT.activity;
        View decor = act == null ? null : act.getWindow().getDecorView();
        if (decor instanceof ViewGroup) {
            // فوق المحتوى: أسفل ونهاية الشاشة، فوق شريط التنقل
            FrameLayout.LayoutParams p = new FrameLayout.LayoutParams(
                    ViewGroup.LayoutParams.WRAP_CONTENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT);
            p.gravity = Gravity.BOTTOM | Gravity.END;
            p.setMargins(dp(c, 20), dp(c, 20), dp(c, 20), dp(c, 124));
            ((ViewGroup) decor).addView(b, p);
        } else {
            parent.addView(b, SahlUI.lp(parent, 16));
        }
        if (!SahlUI.reducedMotion(c)) {
            b.setScaleX(0.6f); b.setScaleY(0.6f); b.setAlpha(0f);
            b.animate().scaleX(1f).scaleY(1f).alpha(1f)
                    .setDuration(320)
                    .setInterpolator(new DecelerateInterpolator()).start();
        }
        return b;
    }

    private static View snackbarView;

    /** تنبيه_إجراء("اتحفظ"، "تراجع"، دالة؟): شريط سفلي داخلي بإجراء
     *  واختفاء تلقائي بعد 4 ثواني (مش Snackbar مكتبة). */
    public static Object snackbar(Object... a) {
        Object[] cb = new Object[1];
        a = splitCb(a, cb);
        if (a.length != 2)
            throw new RuntimeException(
                    "الدالة «تنبيه_إجراء» بتاخد 2 قيمة، جالها " + a.length);
        Activity act = SahlRT.activity;
        if (act == null) { SahlUI.toast(a[0]); return true; }
        Context c = act;
        View decor = act.getWindow().getDecorView();
        if (!(decor instanceof ViewGroup)) { SahlUI.toast(a[0]); return true; }
        if (snackbarView != null && snackbarView.getParent() != null)
            ((ViewGroup) snackbarView.getParent()).removeView(snackbarView);
        LinearLayout bar = new LinearLayout(c);
        bar.setOrientation(LinearLayout.HORIZONTAL);
        bar.setGravity(Gravity.CENTER_VERTICAL);
        bar.setPadding(dp(c, 18), dp(c, 10), dp(c, 10), dp(c, 10));
        bar.setBackground(SahlUI.rounded(0xFF242422, 18, c));
        SahlUI.softShadow(bar, SahlUI.ELEVATION_HIGH);
        TextView msg = label(c, text(a[0]), 14, Color.WHITE, false);
        bar.addView(msg, new LinearLayout.LayoutParams(
                0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        Button action = pill(c, text(a[1]), true);
        bar.addView(action);
        FrameLayout.LayoutParams p = new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT);
        p.gravity = Gravity.BOTTOM;
        p.setMargins(dp(c, 16), dp(c, 16), dp(c, 16), dp(c, 96));
        ((ViewGroup) decor).addView(bar, p);
        snackbarView = bar;
        bar.setAlpha(0f);
        bar.setTranslationY(dp(c, 24));
        bar.animate().alpha(1f).translationY(0f).setDuration(280).start();
        Runnable dismiss = () -> {
            if (bar.getParent() != null) {
                bar.animate().alpha(0f).translationY(dp(c, 24))
                        .setDuration(220)
                        .withEndAction(() -> {
                            if (bar.getParent() != null)
                                ((ViewGroup) bar.getParent())
                                        .removeView(bar);
                            if (snackbarView == bar) snackbarView = null;
                        }).start();
            }
        };
        action.setOnClickListener(v -> {
            dismiss.run();
            if (cb[0] != null) {
                try { SahlRT.callFn(cb[0]); }
                catch (Throwable e) { SahlRT.print("خطأ: " + e.getMessage()); }
            }
        });
        bar.postDelayed(dismiss, 4000);
        bar.announceForAccessibility(text(a[0]));
        return true;
    }

    /** حرك_عنصر(عنصر، "نبض"، مدة؟): ظهور/انزلاق/نبض/تكبير/دوران/اهتزاز. */
    public static Object animateElement(Object view, Object kind,
                                        Object... rest) {
        String k = text(kind);
        boolean known = false;
        for (String s : new String[]{"ظهور", "انزلاق", "نبض", "تكبير",
                "دوران", "اهتزاز", "fade", "slide", "pulse", "zoom",
                "rotate", "shake"}) {
            if (s.equals(k)) known = true;
        }
        if (!known)
            throw new RuntimeException("حركة مش معروفة «" + k
                    + "» — المتاح: ظهور، انزلاق، نبض، تكبير، دوران، اهتزاز");
        if (!(view instanceof View)) return view;
        View v = (View) view;
        long dur = rest.length > 0 && rest[0] instanceof Number
                ? Math.max(60, Math.min(3000, (long) num(rest[0]))) : 0;
        v.post(() -> {
            if (SahlUI.reducedMotion(v.getContext())) return;
            Context c = v.getContext();
            switch (k) {
                case "انزلاق": case "slide":
                    v.setAlpha(0f);
                    v.setTranslationY(dp(c, 36));
                    v.animate().alpha(1f).translationY(0f)
                            .setDuration(dur > 0 ? dur : 380).start();
                    break;
                case "نبض": case "pulse":
                    v.animate().scaleX(1.05f).scaleY(1.05f)
                            .setDuration(dur > 0 ? dur / 2 : 220)
                            .withEndAction(() -> v.animate()
                                    .scaleX(1f).scaleY(1f)
                                    .setDuration(dur > 0 ? dur / 2 : 220)
                                    .start()).start();
                    break;
                case "تكبير": case "zoom":
                    v.setAlpha(0f); v.setScaleX(0.9f); v.setScaleY(0.9f);
                    v.animate().alpha(1f).scaleX(1f).scaleY(1f)
                            .setDuration(dur > 0 ? dur : 340).start();
                    break;
                case "دوران": case "rotate":
                    v.setRotation(0f);
                    v.animate().rotation(360f)
                            .setDuration(dur > 0 ? dur : 560)
                            .withEndAction(() -> v.setRotation(0f)).start();
                    break;
                case "اهتزاز": case "shake": {
                    android.animation.ObjectAnimator shake =
                            android.animation.ObjectAnimator.ofFloat(
                                    v, "translationX", 0, -10, 10, -8, 8,
                                    -4, 4, 0);
                    shake.setDuration(dur > 0 ? dur : 420);
                    shake.start();
                    break;
                }
                default: // ظهور / fade
                    v.setAlpha(0f);
                    v.setTranslationY(dp(c, 14));
                    v.animate().alpha(1f).translationY(0f)
                            .setDuration(dur > 0 ? dur : 320).start();
                    break;
            }
        });
        return view;
    }

    /** حرك_أبناء(حاوية، حركة؟): دخول متتابع لأبناء الحاوية. */
    public static Object staggerChildren(Object view, Object... rest) {
        if (view instanceof ViewGroup) {
            ViewGroup group = (ViewGroup) view;
            String kind = rest.length > 0 ? text(rest[0]) : "ظهور";
            for (int i = 0; i < group.getChildCount(); i++) {
                final View child = group.getChildAt(i);
                final int index = i;
                child.postDelayed(() -> animateElement(child, kind),
                        Math.min(index * 60L, 600));
            }
        }
        return view;
    }

    private static String transition = "ظهور";

    /** انتقال_صفحة("انزلاق"): حركة تنقل الصفحات الجاية. */
    public static Object pageTransition(Object kind) {
        String k = text(kind);
        boolean known = false;
        for (String s : new String[]{"ظهور", "انزلاق", "تكبير", "بدون",
                "fade", "slide", "zoom", "none"}) {
            if (s.equals(k)) known = true;
        }
        if (!known)
            throw new RuntimeException("انتقال صفحة مش معروف «" + k
                    + "» — المتاح: ظهور، انزلاق، تكبير، بدون");
        transition = k;
        SahlUI.pageTransitionKind = k;
        return k;
    }

    public static Object currentTransition() { return transition; }

    /** حجم_خط(عنصر، 18) */
    public static Object setFontSize(Object view, Object size) {
        double s = num(size);
        if (s < 8 || s > 72)
            throw new RuntimeException("حجم_خط من 8 لـ72");
        if (view instanceof TextView) {
            TextView t = (TextView) view;
            t.post(() -> t.setTextSize((float) s));
        }
        return view;
    }

    /** تباعد_أسطر(عنصر، 1.6) */
    public static Object setLineSpacing(Object view, Object mult) {
        double m = num(mult);
        if (m < 1 || m > 3)
            throw new RuntimeException("تباعد_أسطر من 1 لـ3");
        if (view instanceof TextView) {
            TextView t = (TextView) view;
            t.post(() -> t.setLineSpacing(0, (float) m));
        }
        return view;
    }

    /** وزن_خط(عنصر، "عريض"|"عادي") */
    public static Object setFontWeight(Object view, Object weight) {
        String w = text(weight);
        if (!w.equals("عريض") && !w.equals("عادي")
                && !w.equals("bold") && !w.equals("regular"))
            throw new RuntimeException("وزن_خط: عريض أو عادي");
        boolean bold = w.equals("عريض") || w.equals("bold");
        if (view instanceof TextView) {
            TextView t = (TextView) view;
            t.post(() -> t.setTypeface(SahlUI.font(bold)));
        }
        return view;
    }

    /** مكونات_واجهة(): أسماء مكونات موجة 15 العربية. */
    public static Object uiComponents() {
        List<String> names = new ArrayList<>();
        for (String s : new String[]{"اختيار_مقسم", "اختيار_واحد",
                "بطاقة_إحصائية", "ترويسة_صفحة", "تقدم_مقسم",
                "تقييم_نجوم", "حالة_خطأ", "حالة_فارغة", "حلقة_تقدم",
                "خط_زمني", "زر_عائم", "رقائق_اختيار", "عداد_كمية",
                "عنوان_قسم", "قائمة_غنية", "قائمة_منسدلة", "قابل_للطي",
                "مؤشر_خطوات", "مجموعة_صور_رمزية", "مربع_اختيار",
                "معرض_أفقي", "منزلق", "هيكل_تحميل", "حقل_موسوم"}) {
            names.add(s);
        }
        java.util.Collections.sort(names);
        return names;
    }
}
