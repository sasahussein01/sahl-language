package com.sahl.runtime;

import android.app.Activity;
import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Rect;
import android.graphics.RectF;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.RippleDrawable;
import android.text.Editable;
import android.text.TextWatcher;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;
import android.widget.EditText;
import android.widget.HorizontalScrollView;
import android.widget.LinearLayout;
import android.widget.TextView;

import java.io.InputStream;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * موجة E — ألعاب ووسائط وذكاء وويب: لوحة نقاط وشريط حياة
 * وخريطة مستويات وعصا تحكم افتراضية باللمس، شريط ترجمة
 * فيديو وقص صوت ومقارنة صور قبل/بعد بالسحب ومنتقي فلتر،
 * بطاقة نموذج ومحرر طلب بمتغيرات ومقياس ثقة وقائمة أدوات،
 * شريط روابط ومدير تبويبات وبطاقة مقال ومؤشر تحميل.
 * نفس دلالات sahl_lang/wave_e.py.
 * حدود صادقة: بطاقة النموذج/محرر الطلب/الأدوات إعدادات
 * محلية مش خدمة ذكاء؛ التبويبات والروابط حالة تنقل https
 * بس مش محرك متصفح؛ مؤشر التحميل حالة معروضة مش تنزيل
 * فعلي؛ قص الصوت اختيار مدى مش تحرير ملف؛ الفلتر اختيار
 * وشدة مش معالجة بكسلات.
 */
public final class SahlWaveE {
    private SahlWaveE() {}

    private static final int[] PALETTE = {
        0xFF256B57, 0xFF4E8A74, 0xFF8A6D3B,
        0xFF2C6E7F, 0xFF7FB894, 0xFFB08968,
        0xFF5B7A6F, 0xFF9C7B54};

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
    private static Object clamp(Object value, double lo, double hi) {
        if (lo > hi) { double t = lo; lo = hi; hi = t; }
        return norm(Math.max(lo, Math.min(hi, num(value))));
    }
    private static Object round1(double v) {
        return norm(Math.floor(v * 10 + 0.5) / 10);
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
            if (kind.equals(m.get("__ui_e"))) return m;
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
    @SuppressWarnings("unchecked")
    private static List<Object> copyList(Object value) {
        List<Object> out = new ArrayList<>();
        for (Object x : (List<Object>) value)
            out.add(x instanceof Map
                    ? new LinkedHashMap<>((Map<String, Object>) x) : x);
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
    /** بطاقة بعنوان وأيقونة وجسم ديناميكي يتبني عند كل تحديث. */
    private static LinearLayout shell(ViewGroup parent, String kind,
                                      String iconName, String title,
                                      Map<String, Object> m,
                                      Object cb) {
        Context c = parent.getContext();
        LinearLayout box = card(parent);
        Map<String, Object> st = state(box);
        st.putAll(m);
        st.put("__ui_e", kind);
        st.put("__cb", cb);
        m.clear();
        m.putAll(st);
        // نرجع نفس خريطة الوسم عشان التحديثات تبان
        LinearLayout head = row(c);
        head.addView(icon(c, iconName, 20, SahlUI.ACCENT));
        TextView t = label(c, title, 15f, SahlUI.TEXT, true);
        LinearLayout.LayoutParams lp = weight();
        lp.setMarginStart(dp(c, 8));
        head.addView(t, lp);
        box.addView(head, SahlUI.lp(box, 2));
        LinearLayout body = new LinearLayout(c);
        body.setOrientation(LinearLayout.VERTICAL);
        box.addView(body, SahlUI.lp(box, 8));
        st.put("__body", body);
        st.put("__box", box);
        return box;
    }
    private static Map<String, Object> stOf(LinearLayout box) {
        return state(box);
    }
    private static LinearLayout bodyOf(Map<String, Object> m) {
        return (LinearLayout) m.get("__body");
    }
    private static void addText(LinearLayout body, String s,
                                float size, int color, boolean bold) {
        TextView t = label(body.getContext(), s, size, color, bold);
        body.addView(t, SahlUI.lp(body, 4));
    }
    private static LinearLayout pillRow(LinearLayout body) {
        Context c = body.getContext();
        HorizontalScrollView scroll = new HorizontalScrollView(c);
        scroll.setHorizontalScrollBarEnabled(false);
        LinearLayout r = row(c);
        scroll.addView(r);
        body.addView(scroll, SahlUI.lp(body, 6));
        return r;
    }
    private static void addPill(LinearLayout r, String s,
                                boolean primary, Runnable onTap) {
        TextView p = pill(r.getContext(), s, primary);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT,
                ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.setMarginEnd(dp(r.getContext(), 8));
        p.setLayoutParams(lp);
        if (onTap != null) p.setOnClickListener(v -> onTap.run());
        r.addView(p);
    }

    // ---------------- دوال نقية (مفسر = Java بالحرف) ----------------
    public static Object normalizeHttps(Object value) {
        String t = text(value).trim().replace(" ", "");
        if (t.isEmpty()) return "";
        String low = t.toLowerCase();
        if (low.startsWith("http://")) t = "https://" + t.substring(7);
        else if (t.contains("://")) {
            if (!low.startsWith("https://")) return "";
        } else if (t.split("/")[0].contains(":")) return "";
        else t = "https://" + t;
        String rest = t.substring(8);
        String host = rest.split("/")[0].split("\\?")[0].split("#")[0];
        if (host.isEmpty() || !host.contains(".")
                || host.startsWith(".") || host.endsWith(".")
                || host.contains("..")) return "";
        if (!host.matches("[A-Za-z0-9.\\-]+(:\\d{1,5})?")) return "";
        return t;
    }
    public static Object healthPercent(Object current, Object maximum) {
        double max = num(maximum);
        if (max <= 0) return 0L;
        double pct = Math.max(0, Math.min(100, num(current) / max * 100));
        return round1(pct);
    }
    private static String[] playerPair(Object item) {
        Map<String, Object> m = mapOf(item);
        List<Object> pair = listOf(item);
        if (m != null) {
            Object name = getAny(m, "اسم", "name");
            if (name == null) name = getAny(m, "عنوان", "title");
            Object score = getAny(m, "نقاط", "score");
            if (score == null) score = getAny(m, "قيمة", "value");
            return new String[]{text(name), text(norm(num(score)))};
        }
        if (pair != null && pair.size() >= 2)
            return new String[]{text(pair.get(0)),
                    text(norm(num(pair.get(1))))};
        return new String[]{"", "0"};
    }
    public static Object pointsWinner(Object players) {
        List<Object> list = listOf(players);
        if (list == null || list.isEmpty()) return "";
        String best = "";
        Double bestScore = null;
        for (Object item : list) {
            String[] p = playerPair(item);
            double score = num(p[1]);
            if (bestScore == null || score > bestScore) {
                best = p[0];
                bestScore = score;
            }
        }
        return best;
    }
    public static Object joystickDirection(Object x, Object y) {
        return joystickDirection(x, y, 0.15);
    }
    public static Object joystickDirection(Object x, Object y,
                                           Object deadzone) {
        double xv = num(x), yv = num(y);
        double zone = Math.max(0, Math.min(0.9, num(deadzone)));
        if (Math.hypot(xv, yv) <= zone) return "ثابت";
        double angle = Math.toDegrees(Math.atan2(-yv, xv));
        if (angle < 0) angle += 360;
        String[] names = {"يمين", "يمين فوق", "فوق", "يسار فوق",
                "يسار", "يسار تحت", "تحت", "يمين تحت"};
        return names[(int) ((angle + 22.5) / 45) % 8];
    }
    public static Object formatMediaTime(Object seconds) {
        long total = (long) Math.max(0, num(seconds));
        long hours = total / 3600;
        long minutes = (total % 3600) / 60;
        long secs = total % 60;
        if (hours > 0)
            return hours + ":" + String.format("%02d:%02d", minutes, secs);
        return minutes + ":" + String.format("%02d", secs);
    }
    private static final Pattern VAR_RE =
            Pattern.compile("\\{([^{}]+)\\}");
    public static Object promptVariables(Object template) {
        List<Object> out = new ArrayList<>();
        Matcher mt = VAR_RE.matcher(text(template));
        while (mt.find()) {
            String name = mt.group(1).trim();
            if (!name.isEmpty() && !out.contains(name)) out.add(name);
        }
        return out;
    }
    public static Object fillPromptTemplate(Object template,
                                            Object values) {
        Map<String, Object> vals = mapOf(values);
        Matcher mt = VAR_RE.matcher(text(template));
        StringBuffer sb = new StringBuffer();
        while (mt.find()) {
            String name = mt.group(1).trim();
            String rep = vals != null && vals.containsKey(name)
                    ? text(vals.get(name)) : mt.group(0);
            mt.appendReplacement(sb, Matcher.quoteReplacement(rep));
        }
        mt.appendTail(sb);
        return sb.toString();
    }
    public static Object confidenceLevel(Object percent) {
        double pct = Math.max(0, Math.min(100, num(percent)));
        if (pct < 50) return "منخفضة";
        if (pct < 75) return "متوسطة";
        if (pct < 90) return "عالية";
        return "عالية جداً";
    }
    public static Object articleReadingMinutes(Object words) {
        double w = num(words);
        if (w <= 0) return 0L;
        return (long) Math.max(1, Math.ceil(w / 200));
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
    private static List<Map<String, Object>> validatePlayers(Object v) {
        List<Map<String, Object>> out = new ArrayList<>();
        List<String> names = new ArrayList<>();
        for (Object item : items(v, 2, 8, "لوحة_نقاط_لعبة")) {
            String[] p = playerPair(item);
            double score = num(p[1]);
            if (p[0].isEmpty() || names.contains(p[0]))
                throw new RuntimeException(
                        "لاعب لوحة نقاط من غير اسم أو اسمه مكرر");
            if (score < 0) throw new RuntimeException(
                    "نقاط اللاعب ماينفعش تكون سالبة");
            names.add(p[0]);
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("اسم", p[0]);
            o.put("نقاط", norm(score));
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateLevels(Object v) {
        List<Map<String, Object>> out = new ArrayList<>();
        List<String> titles = new ArrayList<>();
        for (Object item : items(v, 2, 30, "خريطة_مستوى_لعبة")) {
            Map<String, Object> m = mapOf(item);
            String title = m != null
                    ? text(getAny(m, "عنوان", "title")) : text(item);
            int stars = m != null ? (int) num(clamp(
                    getAny(m, "نجوم", "stars"), 0, 3)) : 0;
            if (title.isEmpty() || titles.contains(title))
                throw new RuntimeException(
                        "مستوى لعبة من غير عنوان أو عنوانه مكرر");
            titles.add(title);
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("عنوان", title);
            o.put("نجوم", (long) stars);
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateCues(Object v) {
        List<Map<String, Object>> out = new ArrayList<>();
        Double last = null;
        for (Object item : items(v, 1, 100, "شريط_ترجمة_فيديو")) {
            Map<String, Object> m = mapOf(item);
            List<Object> pair = listOf(item);
            double at;
            String cueText;
            if (m != null) {
                Object t = getAny(m, "وقت", "time");
                at = t == null ? -1 : num(t);
                cueText = text(getAny(m, "نص", "text"));
            } else if (pair != null && pair.size() >= 2) {
                at = num(pair.get(0));
                cueText = text(pair.get(1));
            } else throw new RuntimeException(
                    "سطر ترجمة لازم {وقت، نص}");
            if (at < 0 || cueText.isEmpty())
                throw new RuntimeException(
                        "سطر ترجمة وقته سالب أو نصه فاضي");
            if (last != null && at < last)
                throw new RuntimeException(
                        "أسطر الترجمة لازم مرتبة بالوقت تصاعدياً");
            last = at;
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("وقت", norm(at));
            o.put("نص", cueText);
            out.add(o);
        }
        return out;
    }
    private static List<String> validateFilters(Object v) {
        List<String> out = new ArrayList<>();
        for (Object item : items(v, 2, 12, "منتقي_فلتر_صورة")) {
            Map<String, Object> m = mapOf(item);
            String title = m != null
                    ? text(getAny(m, "عنوان", "title")) : text(item);
            if (title.isEmpty() || out.contains(title))
                throw new RuntimeException("فلتر صورة فاضي أو مكرر");
            out.add(title);
        }
        return out;
    }
    private static List<Map<String, Object>> validateTools(Object v) {
        List<Map<String, Object>> out = new ArrayList<>();
        List<String> names = new ArrayList<>();
        for (Object item : items(v, 1, 20, "قائمة_أدوات_ذكاء")) {
            Map<String, Object> m = mapOf(item);
            String name;
            String desc = "";
            boolean on = true;
            if (m != null) {
                Object n = getAny(m, "اسم", "name");
                if (n == null) n = getAny(m, "عنوان", "title");
                name = text(n);
                desc = text(getAny(m, "وصف", "desc"));
                Object e = getAny(m, "مفعل", "enabled");
                on = e == null || Boolean.TRUE.equals(e)
                        || (e instanceof Number && num(e) != 0);
            } else name = text(item);
            if (name.isEmpty() || names.contains(name))
                throw new RuntimeException(
                        "أداة ذكاء من غير اسم أو اسمها مكرر");
            names.add(name);
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("اسم", name);
            o.put("وصف", desc);
            o.put("مفعل", on);
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateLinks(
            Object v, int lo, int hi, String label) {
        List<Map<String, Object>> out = new ArrayList<>();
        List<String> titles = new ArrayList<>();
        for (Object item : items(v, lo, hi, label)) {
            Map<String, Object> m = mapOf(item);
            List<Object> pair = listOf(item);
            String title, url;
            if (m != null) {
                title = text(getAny(m, "عنوان", "title"));
                url = text(normalizeHttps(getAny(m, "رابط", "url")));
            } else if (pair != null && pair.size() >= 2) {
                title = text(pair.get(0));
                url = text(normalizeHttps(pair.get(1)));
            } else throw new RuntimeException(
                    "عنصر " + label + " لازم {عنوان، رابط}");
            if (title.isEmpty() || titles.contains(title))
                throw new RuntimeException("عنصر " + label
                        + " من غير عنوان أو عنوانه مكرر");
            if (url.isEmpty()) throw new RuntimeException(
                    label + " روابط https بس: «" + title + "»");
            titles.add(title);
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("عنوان", title);
            o.put("رابط", url);
            out.add(o);
        }
        return out;
    }

    // ---------------- عروض Canvas ----------------
    /** شريط نسبة عام: حياة/ثقة/تحميل/فلتر/ترجمة/قص/مستويات. */
    private static final class BarView extends View {
        private final Map<String, Object> m;
        private final String kind;
        BarView(Context c, Map<String, Object> state, String kind) {
            super(c);
            this.m = state;
            this.kind = kind;
            setContentDescription(kind);
        }
        @Override protected void onMeasure(int w, int h) {
            int width = MeasureSpec.getSize(w);
            if (width <= 0) width = dp(getContext(), 320);
            setMeasuredDimension(width, dp(getContext(), 30));
        }
        @SuppressWarnings("unchecked")
        @Override protected void onDraw(Canvas canvas) {
            super.onDraw(canvas);
            Context c = getContext();
            Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
            float pad = dp(c, 2), w = getWidth() - pad * 2;
            float top = dp(c, 8), height = dp(c, 14);
            p.setStyle(Paint.Style.FILL);
            p.setColor(SahlUI.SURFACE_HIGH);
            canvas.drawRoundRect(new RectF(pad, top, pad + w,
                    top + height), dp(c, 7), dp(c, 7), p);
            double from = 0, to = 0;
            int color = PALETTE[0];
            if ("حياة".equals(kind)) {
                to = num(healthPercent(m.get("current"),
                        m.get("maximum"))) / 100;
                color = to > 0.5 ? PALETTE[0]
                        : to > 0.25 ? PALETTE[2] : 0xFFB3261E;
            } else if ("قص".equals(kind)) {
                double dur = Math.max(1, num(m.get("duration")));
                from = num(m.get("start")) / dur;
                to = num(m.get("end")) / dur;
                color = PALETTE[3];
            } else if ("ترجمة".equals(kind)) {
                double dur = Math.max(1, num(m.get("duration")));
                to = num(m.get("time")) / dur;
                color = PALETTE[1];
                p.setColor(SahlUI.OUTLINE);
                List<Map<String, Object>> cues =
                        (List<Map<String, Object>>) m.get("cues");
                for (Map<String, Object> cue : cues) {
                    float x = pad + (float) (w
                            * num(cue.get("وقت")) / dur);
                    canvas.drawRect(x, top, x + dp(c, 2),
                            top + height, p);
                }
            } else if ("مستويات".equals(kind)) {
                List<Object> done = (List<Object>) m.get("completed");
                List<Object> levels = (List<Object>) m.get("levels");
                to = levels.isEmpty() ? 0
                        : (double) done.size() / levels.size();
            } else { // ثقة / تحميل / فلتر: percent أو intensity
                Object v = m.containsKey("percent")
                        ? m.get("percent") : m.get("intensity");
                to = num(v) / 100;
                if ("تحميل".equals(kind)
                        && "فشل".equals(text(m.get("state"))))
                    color = 0xFFB3261E;
            }
            float x1 = pad + (float) (w * Math.max(0, Math.min(1, from)));
            float x2 = pad + (float) (w * Math.max(0, Math.min(1, to)));
            if (x2 > x1) {
                p.setColor(color);
                canvas.drawRoundRect(new RectF(x1, top,
                        Math.max(x1 + dp(c, 8), x2), top + height),
                        dp(c, 7), dp(c, 7), p);
            }
        }
    }
    private static BarView addBar(LinearLayout body,
                                  Map<String, Object> m, String kind) {
        BarView v = new BarView(body.getContext(), m, kind);
        body.addView(v, SahlUI.lp(body, 6));
        return v;
    }
    /** عصا تحكم باللمس: اسحب المقبض، وسيبه يرجع للوسط. */
    private static final class JoystickView extends View {
        private final Map<String, Object> m;
        JoystickView(Context c, Map<String, Object> state) {
            super(c);
            this.m = state;
            setContentDescription("عصا تحكم افتراضية");
            setClickable(true);
            setFocusable(true);
        }
        @Override protected void onMeasure(int w, int h) {
            int width = MeasureSpec.getSize(w);
            if (width <= 0) width = dp(getContext(), 320);
            setMeasuredDimension(width, dp(getContext(), 200));
        }
        @Override protected void onDraw(Canvas canvas) {
            super.onDraw(canvas);
            Context c = getContext();
            Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
            float cx = getWidth() / 2f, cy = getHeight() / 2f;
            float r = Math.min(cx, cy) - dp(c, 14);
            p.setStyle(Paint.Style.FILL);
            p.setColor(SahlUI.SURFACE_HIGH);
            canvas.drawCircle(cx, cy, r, p);
            p.setStyle(Paint.Style.STROKE);
            p.setStrokeWidth(dp(c, 2));
            p.setColor(SahlUI.OUTLINE);
            canvas.drawCircle(cx, cy, r, p);
            canvas.drawCircle(cx, cy, r * (float) num(m.get("deadzone")),
                    p);
            float kx = cx + (float) num(m.get("x")) * r * 0.72f;
            float ky = cy + (float) num(m.get("y")) * r * 0.72f;
            p.setStyle(Paint.Style.FILL);
            p.setColor(PALETTE[0]);
            canvas.drawCircle(kx, ky, dp(c, 30), p);
            p.setColor(Color.WHITE);
            canvas.drawCircle(kx, ky, dp(c, 12), p);
        }
        @Override public boolean onTouchEvent(MotionEvent e) {
            float cx = getWidth() / 2f, cy = getHeight() / 2f;
            float r = Math.min(cx, cy) - dp(getContext(), 14);
            if (e.getAction() == MotionEvent.ACTION_UP
                    || e.getAction() == MotionEvent.ACTION_CANCEL) {
                moveJoystickState(m, 0, 0);
            } else {
                double x = (e.getX() - cx) / (r * 0.72);
                double y = (e.getY() - cy) / (r * 0.72);
                double len = Math.hypot(x, y);
                if (len > 1) { x /= len; y /= len; }
                moveJoystickState(m, x, y);
            }
            getParent().requestDisallowInterceptTouchEvent(
                    e.getAction() != MotionEvent.ACTION_UP);
            return true;
        }
    }
    /** مقارنة صور قبل/بعد: اسحب الخط، القبل مقصوص بالنسبة. */
    private static final class CompareView extends View {
        private final Map<String, Object> m;
        private Bitmap beforeBmp, afterBmp;
        private boolean tried;
        CompareView(Context c, Map<String, Object> state) {
            super(c);
            this.m = state;
            setContentDescription("مقارنة صور قبل وبعد");
            setClickable(true);
            setFocusable(true);
        }
        @Override protected void onMeasure(int w, int h) {
            int width = MeasureSpec.getSize(w);
            if (width <= 0) width = dp(getContext(), 320);
            setMeasuredDimension(width, dp(getContext(), 190));
        }
        private void drawCover(Canvas canvas, Bitmap bmp,
                               float clipRight) {
            if (bmp == null) return;
            float scale = Math.max((float) getWidth() / bmp.getWidth(),
                    (float) getHeight() / bmp.getHeight());
            float dw = bmp.getWidth() * scale;
            float dh = bmp.getHeight() * scale;
            float left = (getWidth() - dw) / 2;
            float top = (getHeight() - dh) / 2;
            canvas.save();
            canvas.clipRect(0, 0, clipRight, getHeight());
            canvas.drawBitmap(bmp, null,
                    new RectF(left, top, left + dw, top + dh),
                    new Paint(Paint.ANTI_ALIAS_FLAG
                            | Paint.FILTER_BITMAP_FLAG));
            canvas.restore();
        }
        @Override protected void onDraw(Canvas canvas) {
            super.onDraw(canvas);
            Context c = getContext();
            if (!tried) {
                tried = true;
                beforeBmp = assetBitmap(text(m.get("before")));
                afterBmp = assetBitmap(text(m.get("after")));
            }
            Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
            p.setStyle(Paint.Style.FILL);
            p.setColor(SahlUI.SURFACE_HIGH);
            canvas.drawRoundRect(new RectF(0, 0, getWidth(),
                    getHeight()), dp(c, 16), dp(c, 16), p);
            float split = (float) (getWidth()
                    * num(m.get("percent")) / 100);
            drawCover(canvas, afterBmp, getWidth());
            drawCover(canvas, beforeBmp, split);
            if (beforeBmp == null && afterBmp == null) {
                p.setColor(SahlUI.TEXT_DIM);
                p.setTextSize(dp(c, 13));
                p.setTextAlign(Paint.Align.CENTER);
                canvas.drawText("صور الأصول مش موجودة",
                        getWidth() / 2f, getHeight() / 2f, p);
            }
            p.setColor(Color.WHITE);
            canvas.drawRect(split - dp(c, 2), 0,
                    split + dp(c, 2), getHeight(), p);
            p.setColor(PALETTE[0]);
            canvas.drawCircle(split, getHeight() / 2f, dp(c, 18), p);
            p.setColor(Color.WHITE);
            p.setTextSize(dp(c, 13));
            p.setTextAlign(Paint.Align.CENTER);
            canvas.drawText("<>", split,
                    getHeight() / 2f + dp(c, 5), p);
            p.setTextSize(dp(c, 12));
            p.setTextAlign(Paint.Align.LEFT);
            canvas.drawText("قبل", dp(c, 12), dp(c, 22), p);
            p.setTextAlign(Paint.Align.RIGHT);
            canvas.drawText("بعد", getWidth() - dp(c, 12),
                    dp(c, 22), p);
        }
        @Override public boolean onTouchEvent(MotionEvent e) {
            if (e.getAction() == MotionEvent.ACTION_DOWN
                    || e.getAction() == MotionEvent.ACTION_MOVE) {
                double pct = e.getX() * 100.0 / Math.max(1, getWidth());
                setCompareState(m, pct);
                getParent().requestDisallowInterceptTouchEvent(true);
                return true;
            }
            if (e.getAction() == MotionEvent.ACTION_UP
                    || e.getAction() == MotionEvent.ACTION_CANCEL) {
                getParent().requestDisallowInterceptTouchEvent(false);
                return true;
            }
            return super.onTouchEvent(e);
        }
    }

    // ---------------- ألعاب: لوحة نقاط ----------------
    @SuppressWarnings("unchecked")
    private static List<Object> scoreboardOut(Map<String, Object> m) {
        return copyList(m.get("players"));
    }
    public static Object gameScoreboard(ViewGroup parent,
                                        Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "لوحة_نقاط_لعبة");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("players", validatePlayers(a[0]));
        LinearLayout box = shell(parent, "لوحة_نقاط_لعبة", "star",
                "لوحة نقاط اللعبة", m, cb[0]);
        final Map<String, Object> st = stOf(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            String winner = text(pointsWinner(st.get("players")));
            List<Map<String, Object>> players =
                    (List<Map<String, Object>>) st.get("players");
            for (int i = 0; i < players.size(); i++) {
                final int idx = i;
                Map<String, Object> pl = players.get(i);
                LinearLayout r = row(body.getContext());
                r.addView(icon(body.getContext(),
                        text(pl.get("اسم")).equals(winner)
                                ? "star" : "person",
                        20, PALETTE[i % PALETTE.length]));
                TextView name = label(body.getContext(),
                        text(pl.get("اسم")), 15f, SahlUI.TEXT, true);
                LinearLayout.LayoutParams lp = weight();
                lp.setMarginStart(dp(body.getContext(), 8));
                r.addView(name, lp);
                r.addView(label(body.getContext(),
                        text(pl.get("نقاط")) + " نقطة", 14f,
                        SahlUI.ACCENT, true));
                TextView plus = pill(body.getContext(), "+10", false);
                LinearLayout.LayoutParams pp =
                        new LinearLayout.LayoutParams(
                                ViewGroup.LayoutParams.WRAP_CONTENT,
                                ViewGroup.LayoutParams.WRAP_CONTENT);
                pp.setMarginStart(dp(body.getContext(), 8));
                plus.setLayoutParams(pp);
                plus.setOnClickListener(v -> addPointsState(st, idx, 10));
                r.addView(plus);
                body.addView(r, SahlUI.lp(body, 6));
            }
            addText(body, "المتصدر: " + winner, 13.5f,
                    SahlUI.TEXT_DIM, false);
        });
        redraw(st);
        return box;
    }
    @SuppressWarnings("unchecked")
    private static Object addPointsState(Map<String, Object> m,
                                         Object player, Object delta) {
        List<Map<String, Object>> players =
                (List<Map<String, Object>>) m.get("players");
        int idx = indexOf(titlesOf(players, "اسم"), player, "لاعب");
        players.get(idx).put("نقاط", norm(Math.max(0,
                num(players.get(idx).get("نقاط")) + num(delta))));
        redraw(m);
        List<Object> out = scoreboardOut(m);
        fire(m, out);
        return out;
    }
    public static Object scoreboardValue(Object view) {
        return scoreboardOut(handle(view, "لوحة_نقاط_لعبة",
                "قيمة_نقاط_لعبة"));
    }
    public static Object addGamePoints(Object view, Object player,
                                       Object delta) {
        return addPointsState(handle(view, "لوحة_نقاط_لعبة",
                "ضف_نقاط_لعبة"), player, delta);
    }
    public static Object scoreboardWinner(Object view) {
        return pointsWinner(handle(view, "لوحة_نقاط_لعبة",
                "فائز_لوحة_نقاط").get("players"));
    }
    @SuppressWarnings("unchecked")
    public static Object resetScoreboard(Object view) {
        Map<String, Object> m = handle(view, "لوحة_نقاط_لعبة",
                "صفر_نقاط_لعبة");
        for (Map<String, Object> p
                : (List<Map<String, Object>>) m.get("players"))
            p.put("نقاط", 0L);
        redraw(m);
        List<Object> out = scoreboardOut(m);
        fire(m, out);
        return out;
    }
    public static Object updateScoreboard(Object view, Object value) {
        Map<String, Object> m = handle(view, "لوحة_نقاط_لعبة",
                "حدث_نقاط_لعبة");
        m.put("players", validatePlayers(value));
        redraw(m);
        List<Object> out = scoreboardOut(m);
        fire(m, out);
        return out;
    }

    // ---------------- ألعاب: شريط حياة ----------------
    private static Map<String, Object> healthOut(
            Map<String, Object> m) {
        Map<String, Object> o = new LinkedHashMap<>();
        o.put("عنوان", m.get("title"));
        o.put("حالي", m.get("current"));
        o.put("أقصى", m.get("maximum"));
        o.put("نسبة", healthPercent(m.get("current"),
                m.get("maximum")));
        return o;
    }
    private static Object healthSetState(Map<String, Object> m,
                                         Object value) {
        Object next = clamp(value, 0, num(m.get("maximum")));
        if (!next.equals(m.get("current"))) {
            m.put("current", next);
            redraw(m);
            fire(m, healthOut(m));
        }
        return healthOut(m);
    }
    public static Object gameHealthBar(ViewGroup parent,
                                       Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 3, 3, "شريط_حياة_لعبة");
        if (num(a[2]) <= 0) throw new RuntimeException(
                "شريط_حياة_لعبة الحد الأقصى لازم موجب");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("title", text(a[0]));
        m.put("maximum", norm(num(a[2])));
        m.put("current", clamp(a[1], 0, num(a[2])));
        LinearLayout box = shell(parent, "شريط_حياة_لعبة",
                "favorite", text(a[0]), m, cb[0]);
        final Map<String, Object> st = stOf(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            addBar(body, st, "حياة");
            addText(body, text(st.get("current")) + " / "
                    + text(st.get("maximum")) + "  ("
                    + text(healthPercent(st.get("current"),
                            st.get("maximum"))) + "%)"
                    + (num(st.get("current")) > 0 ? "" : "  — انتهت"),
                    14f, SahlUI.TEXT, true);
            LinearLayout r = pillRow(body);
            addPill(r, "ضرر 10", false, () -> healthSetState(st,
                    num(st.get("current")) - 10));
            addPill(r, "شفاء 10", true, () -> healthSetState(st,
                    num(st.get("current")) + 10));
        });
        redraw(st);
        return box;
    }
    public static Object healthValue(Object view) {
        return healthOut(handle(view, "شريط_حياة_لعبة", "قيمة_حياة"));
    }
    public static Object setHealth(Object view, Object value) {
        return healthSetState(handle(view, "شريط_حياة_لعبة",
                "عين_حياة"), value);
    }
    public static Object damageGame(Object view, Object amount) {
        Map<String, Object> m = handle(view, "شريط_حياة_لعبة",
                "ضرر_لعبة");
        if (num(amount) < 0) throw new RuntimeException(
                "ضرر_لعبة القيمة ماينفعش سالبة");
        return healthSetState(m, num(m.get("current")) - num(amount));
    }
    public static Object healGame(Object view, Object amount) {
        Map<String, Object> m = handle(view, "شريط_حياة_لعبة",
                "شفاء_لعبة");
        if (num(amount) < 0) throw new RuntimeException(
                "شفاء_لعبة القيمة ماينفعش سالبة");
        return healthSetState(m, num(m.get("current")) + num(amount));
    }
    public static Object healthBarPercent(Object view) {
        Map<String, Object> m = handle(view, "شريط_حياة_لعبة",
                "نسبة_حياة_شريط");
        return healthPercent(m.get("current"), m.get("maximum"));
    }
    public static Object isGameAlive(Object view) {
        return num(handle(view, "شريط_حياة_لعبة",
                "هل_حي_لعبة").get("current")) > 0;
    }

    // ---------------- ألعاب: خريطة مستويات ----------------
    @SuppressWarnings("unchecked")
    private static Map<String, Object> levelOut(
            Map<String, Object> m) {
        Map<String, Object> o = new LinkedHashMap<>();
        o.put("حالي", m.get("current"));
        o.put("مفتوح", m.get("unlocked"));
        o.put("مكتمل", new ArrayList<>((List<Object>) m.get("completed")));
        o.put("مستويات", copyList(m.get("levels")));
        return o;
    }
    private static Object levelSelectState(Map<String, Object> m,
                                           Object value) {
        List<Map<String, Object>> levels =
                (List<Map<String, Object>>) m.get("levels");
        int idx = indexOf(titlesOf(levels, "عنوان"), value, "مستوى");
        if (idx >= num(m.get("unlocked")))
            throw new RuntimeException("المستوى «"
                    + text(levels.get(idx).get("عنوان")) + "» لسه مقفول");
        if (idx != num(m.get("current"))) {
            m.put("current", (long) idx);
            redraw(m);
            fire(m, levelOut(m));
        }
        return levelOut(m);
    }
    @SuppressWarnings("unchecked")
    private static Object levelCompleteState(Map<String, Object> m,
                                             Object starsValue) {
        List<Map<String, Object>> levels =
                (List<Map<String, Object>>) m.get("levels");
        List<Object> completed = (List<Object>) m.get("completed");
        int cur = (int) num(m.get("current"));
        int stars = starsValue == null ? 1
                : (int) num(clamp(starsValue, 0, 3));
        levels.get(cur).put("نجوم", (long) Math.max(
                (int) num(levels.get(cur).get("نجوم")), stars));
        String title = text(levels.get(cur).get("عنوان"));
        if (!completed.contains(title)) completed.add(title);
        m.put("unlocked", (long) Math.max(num(m.get("unlocked")),
                Math.min(levels.size(), cur + 2)));
        if (cur + 1 < levels.size()) m.put("current", (long) (cur + 1));
        redraw(m);
        fire(m, levelOut(m));
        return levelOut(m);
    }
    public static Object gameLevelMap(ViewGroup parent,
                                      Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 3, "خريطة_مستوى_لعبة");
        List<Map<String, Object>> levels = validateLevels(a[0]);
        int unlocked = a.length > 2
                ? (int) num(clamp(a[2], 1, levels.size())) : 1;
        int current = a.length > 1
                ? (int) num(clamp(a[1], 0, unlocked - 1)) : 0;
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("levels", levels);
        m.put("current", (long) current);
        m.put("unlocked", (long) unlocked);
        m.put("completed", new ArrayList<>());
        LinearLayout box = shell(parent, "خريطة_مستوى_لعبة", "map",
                "خريطة المستويات", m, cb[0]);
        final Map<String, Object> st = stOf(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            addBar(body, st, "مستويات");
            List<Map<String, Object>> lv =
                    (List<Map<String, Object>>) st.get("levels");
            List<Object> done = (List<Object>) st.get("completed");
            LinearLayout r = pillRow(body);
            for (int i = 0; i < lv.size(); i++) {
                final int idx = i;
                boolean locked = i >= num(st.get("unlocked"));
                String starText = "";
                for (int s = 0; s < num(lv.get(i).get("نجوم")); s++)
                    starText += "*";
                String labelText = (locked ? "مقفول " : "")
                        + text(lv.get(i).get("عنوان"))
                        + (starText.isEmpty() ? "" : " " + starText);
                addPill(r, labelText, i == num(st.get("current")),
                        locked ? null
                                : () -> levelSelectState(st, idx));
            }
            addText(body, "مكتمل " + done.size() + " من " + lv.size()
                    + " مستوى", 13.5f, SahlUI.TEXT_DIM, false);
            LinearLayout r2 = pillRow(body);
            addPill(r2, "اكمل المستوى الحالي", true,
                    () -> levelCompleteState(st, 3));
        });
        redraw(st);
        return box;
    }
    public static Object levelMapValue(Object view) {
        return levelOut(handle(view, "خريطة_مستوى_لعبة",
                "قيمة_مستوى_لعبة"));
    }
    public static Object selectGameLevel(Object view, Object value) {
        return levelSelectState(handle(view, "خريطة_مستوى_لعبة",
                "اختر_مستوى_لعبة"), value);
    }
    public static Object completeGameLevel(Object view,
                                           Object... rest) {
        if (rest.length > 1) throw new RuntimeException(
                "«اكمل_مستوى_لعبة» بتاخد 1..2 قيمة، جالها "
                        + (rest.length + 1));
        return levelCompleteState(handle(view, "خريطة_مستوى_لعبة",
                "اكمل_مستوى_لعبة"), rest.length == 1 ? rest[0] : null);
    }
    @SuppressWarnings("unchecked")
    public static Object levelMapProgress(Object view) {
        Map<String, Object> m = handle(view, "خريطة_مستوى_لعبة",
                "تقدم_مستويات");
        List<Object> done = (List<Object>) m.get("completed");
        List<Object> levels = (List<Object>) m.get("levels");
        return round1(done.size() * 100.0 / levels.size());
    }

    // ---------------- ألعاب: عصا تحكم ----------------
    private static Map<String, Object> joystickOut(
            Map<String, Object> m) {
        Map<String, Object> o = new LinkedHashMap<>();
        o.put("س", m.get("x"));
        o.put("ص", m.get("y"));
        o.put("اتجاه", joystickDirection(m.get("x"), m.get("y"),
                m.get("deadzone")));
        o.put("قوة", round1(Math.min(1, Math.hypot(
                num(m.get("x")), num(m.get("y")))) * 100));
        return o;
    }
    private static Object moveJoystickState(Map<String, Object> m,
                                            Object x, Object y) {
        Object nx = clamp(x, -1, 1);
        Object ny = clamp(y, -1, 1);
        if (!nx.equals(m.get("x")) || !ny.equals(m.get("y"))) {
            m.put("x", nx);
            m.put("y", ny);
            redraw(m);
            fire(m, joystickOut(m));
        }
        return joystickOut(m);
    }
    public static Object virtualJoystick(ViewGroup parent,
                                         Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 0, 2, "عصا_تحكم_افتراضية");
        String title = a.length > 0 ? text(a[0]) : "عصا تحكم";
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("title", title);
        m.put("x", 0L);
        m.put("y", 0L);
        m.put("deadzone", a.length > 1 ? clamp(a[1], 0, 0.9) : 0.15);
        LinearLayout box = shell(parent, "عصا_تحكم_افتراضية",
                "touch_app", title, m, cb[0]);
        final Map<String, Object> st = stOf(box);
        // العرض والوصف ثابتين؛ إعادة الرسم تحدثهما بس
        LinearLayout body = bodyOf(st);
        JoystickView view = new JoystickView(body.getContext(), st);
        body.addView(view, SahlUI.lp(body, 4));
        TextView caption = label(body.getContext(), "", 14f,
                SahlUI.TEXT, true);
        caption.setGravity(Gravity.CENTER);
        body.addView(caption, SahlUI.lp(body, 4));
        st.put("__redraw", (Runnable) () -> {
            view.invalidate();
            Map<String, Object> o = joystickOut(st);
            caption.setText("الاتجاه: " + text(o.get("اتجاه"))
                    + "  القوة: " + text(o.get("قوة")) + "%");
        });
        redraw(st);
        return box;
    }
    public static Object joystickValue(Object view) {
        return joystickOut(handle(view, "عصا_تحكم_افتراضية",
                "قيمة_عصا_تحكم"));
    }
    public static Object moveJoystick(Object view, Object x, Object y) {
        return moveJoystickState(handle(view, "عصا_تحكم_افتراضية",
                "حرك_عصا_تحكم"), x, y);
    }
    public static Object resetJoystick(Object view) {
        return moveJoystickState(handle(view, "عصا_تحكم_افتراضية",
                "صفر_عصا_تحكم"), 0, 0);
    }
    public static Object joystickCurrentDirection(Object view) {
        Map<String, Object> m = handle(view, "عصا_تحكم_افتراضية",
                "اتجاه_عصا_حالية");
        return joystickDirection(m.get("x"), m.get("y"),
                m.get("deadzone"));
    }

    // ---------------- وسائط: ترجمة فيديو ----------------
    @SuppressWarnings("unchecked")
    private static int subtitleIndex(Map<String, Object> m) {
        List<Map<String, Object>> cues =
                (List<Map<String, Object>>) m.get("cues");
        int idx = -1;
        for (int i = 0; i < cues.size(); i++)
            if (num(cues.get(i).get("وقت")) <= num(m.get("time")))
                idx = i;
        return idx;
    }
    @SuppressWarnings("unchecked")
    private static Map<String, Object> subtitleOut(
            Map<String, Object> m) {
        List<Map<String, Object>> cues =
                (List<Map<String, Object>>) m.get("cues");
        int idx = subtitleIndex(m);
        Map<String, Object> o = new LinkedHashMap<>();
        o.put("وقت", m.get("time"));
        o.put("مدة", m.get("duration"));
        o.put("رقم", (long) idx);
        o.put("نص", idx >= 0 ? cues.get(idx).get("نص") : "");
        return o;
    }
    private static Object subtitleSeekState(Map<String, Object> m,
                                            Object seconds) {
        Object next = clamp(seconds, 0, num(m.get("duration")));
        if (!next.equals(m.get("time"))) {
            m.put("time", next);
            redraw(m);
            fire(m, subtitleOut(m));
        }
        return subtitleOut(m);
    }
    public static Object videoSubtitleTrack(ViewGroup parent,
                                            Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 2, 2, "شريط_ترجمة_فيديو");
        List<Map<String, Object>> cues = validateCues(a[0]);
        if (num(a[1]) <= 0) throw new RuntimeException(
                "شريط_ترجمة_فيديو المدة لازم موجبة");
        if (num(cues.get(cues.size() - 1).get("وقت")) > num(a[1]))
            throw new RuntimeException("آخر سطر ترجمة بعد مدة الفيديو");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("cues", cues);
        m.put("duration", norm(num(a[1])));
        m.put("time", 0L);
        LinearLayout box = shell(parent, "شريط_ترجمة_فيديو",
                "play_arrow", "ترجمة الفيديو", m, cb[0]);
        final Map<String, Object> st = stOf(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            addBar(body, st, "ترجمة");
            Map<String, Object> o = subtitleOut(st);
            addText(body, text(formatMediaTime(o.get("وقت"))) + " / "
                    + text(formatMediaTime(o.get("مدة"))),
                    13f, SahlUI.TEXT_DIM, false);
            addText(body, text(o.get("نص")).isEmpty()
                    ? "—" : text(o.get("نص")), 16f, SahlUI.TEXT, true);
            LinearLayout r = pillRow(body);
            addPill(r, "السابق", false,
                    () -> previousSubtitleState(st));
            addPill(r, "التالي", true, () -> nextSubtitleState(st));
            List<Map<String, Object>> list =
                    (List<Map<String, Object>>) st.get("cues");
            int cur = subtitleIndex(st);
            for (int i = 0; i < list.size(); i++) {
                final int idx = i;
                addText(body, (i == cur ? "▸ " : "  ")
                        + text(formatMediaTime(
                                list.get(i).get("وقت")))
                        + "  " + text(list.get(i).get("نص")),
                        13.5f, i == cur ? SahlUI.ACCENT
                                : SahlUI.TEXT_DIM, i == cur);
            }
        });
        redraw(st);
        return box;
    }
    public static Object subtitleValue(Object view) {
        return subtitleOut(handle(view, "شريط_ترجمة_فيديو",
                "قيمة_ترجمة_فيديو"));
    }
    public static Object seekSubtitle(Object view, Object seconds) {
        return subtitleSeekState(handle(view, "شريط_ترجمة_فيديو",
                "انتقل_ترجمة_فيديو"), seconds);
    }
    @SuppressWarnings("unchecked")
    private static Object nextSubtitleState(Map<String, Object> m) {
        List<Map<String, Object>> cues =
                (List<Map<String, Object>>) m.get("cues");
        int idx = subtitleIndex(m);
        if (idx + 1 < cues.size())
            return subtitleSeekState(m, cues.get(idx + 1).get("وقت"));
        return subtitleOut(m);
    }
    @SuppressWarnings("unchecked")
    private static Object previousSubtitleState(
            Map<String, Object> m) {
        List<Map<String, Object>> cues =
                (List<Map<String, Object>>) m.get("cues");
        int idx = subtitleIndex(m);
        if (idx > 0)
            return subtitleSeekState(m, cues.get(idx - 1).get("وقت"));
        return subtitleSeekState(m, 0);
    }
    public static Object nextSubtitle(Object view) {
        return nextSubtitleState(handle(view, "شريط_ترجمة_فيديو",
                "ترجمة_تالية"));
    }
    public static Object previousSubtitle(Object view) {
        return previousSubtitleState(handle(view, "شريط_ترجمة_فيديو",
                "ترجمة_سابقة"));
    }

    // ---------------- وسائط: قص صوت ----------------
    private static Map<String, Object> trimOut(Map<String, Object> m) {
        Map<String, Object> o = new LinkedHashMap<>();
        o.put("عنوان", m.get("title"));
        o.put("مدة", m.get("duration"));
        o.put("بداية", m.get("start"));
        o.put("نهاية", m.get("end"));
        o.put("مدة_مختارة", norm(num(m.get("end"))
                - num(m.get("start"))));
        return o;
    }
    private static Object trimSetState(Map<String, Object> m,
                                       Object start, Object end) {
        Object s = clamp(start, 0, num(m.get("duration")));
        Object e = clamp(end, 0, num(m.get("duration")));
        if (num(e) <= num(s)) throw new RuntimeException(
                "عين_قص_صوت النهاية لازم بعد البداية");
        if (!s.equals(m.get("start")) || !e.equals(m.get("end"))) {
            m.put("start", s);
            m.put("end", e);
            redraw(m);
            fire(m, trimOut(m));
        }
        return trimOut(m);
    }
    public static Object audioTrimmer(ViewGroup parent,
                                      Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 2, 4, "قص_صوت_تفاعلي");
        if (num(a[1]) <= 0) throw new RuntimeException(
                "قص_صوت_تفاعلي المدة لازم موجبة");
        Object start = a.length > 2 ? clamp(a[2], 0, num(a[1])) : 0L;
        Object end = a.length > 3 ? clamp(a[3], 0, num(a[1]))
                : norm(num(a[1]));
        if (num(end) <= num(start)) throw new RuntimeException(
                "قص_صوت_تفاعلي النهاية لازم بعد البداية");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("title", text(a[0]));
        m.put("duration", norm(num(a[1])));
        m.put("start", start);
        m.put("end", end);
        LinearLayout box = shell(parent, "قص_صوت_تفاعلي", "mic",
                text(a[0]), m, cb[0]);
        final Map<String, Object> st = stOf(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            addBar(body, st, "قص");
            addText(body, "من "
                    + text(formatMediaTime(st.get("start")))
                    + " لـ" + text(formatMediaTime(st.get("end")))
                    + "  — المختار "
                    + text(formatMediaTime(
                            num(st.get("end")) - num(st.get("start")))),
                    14f, SahlUI.TEXT, true);
            LinearLayout r = pillRow(body);
            addPill(r, "بداية -5", false, () -> {
                try { trimSetState(st, num(st.get("start")) - 5,
                        st.get("end")); } catch (RuntimeException ignored) {}
            });
            addPill(r, "بداية +5", false, () -> {
                try { trimSetState(st, num(st.get("start")) + 5,
                        st.get("end")); } catch (RuntimeException ignored) {}
            });
            addPill(r, "نهاية -5", false, () -> {
                try { trimSetState(st, st.get("start"),
                        num(st.get("end")) - 5); }
                catch (RuntimeException ignored) {}
            });
            addPill(r, "نهاية +5", true, () -> {
                try { trimSetState(st, st.get("start"),
                        num(st.get("end")) + 5); }
                catch (RuntimeException ignored) {}
            });
        });
        redraw(st);
        return box;
    }
    public static Object audioTrimValue(Object view) {
        return trimOut(handle(view, "قص_صوت_تفاعلي", "قيمة_قص_صوت"));
    }
    public static Object setAudioTrim(Object view, Object start,
                                      Object end) {
        return trimSetState(handle(view, "قص_صوت_تفاعلي",
                "عين_قص_صوت"), start, end);
    }
    public static Object audioTrimLength(Object view) {
        Map<String, Object> m = handle(view, "قص_صوت_تفاعلي",
                "مدة_قص_صوت");
        return norm(num(m.get("end")) - num(m.get("start")));
    }

    // ---------------- وسائط: مقارنة صور ----------------
    private static Map<String, Object> compareOut(
            Map<String, Object> m) {
        Map<String, Object> o = new LinkedHashMap<>();
        o.put("قبل", m.get("before"));
        o.put("بعد", m.get("after"));
        o.put("نسبة", m.get("percent"));
        return o;
    }
    private static Object setCompareState(Map<String, Object> m,
                                          Object percent) {
        Object next = clamp(percent, 0, 100);
        if (!next.equals(m.get("percent"))) {
            m.put("percent", next);
            redraw(m);
            fire(m, compareOut(m));
        }
        return compareOut(m);
    }
    public static Object beforeAfterImage(ViewGroup parent,
                                          Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 2, 3, "مقارنة_صور_قبل_بعد");
        if (text(a[0]).isEmpty() || text(a[1]).isEmpty())
            throw new RuntimeException(
                    "مقارنة_صور_قبل_بعد محتاجة مسارين صور أصول");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("before", text(a[0]));
        m.put("after", text(a[1]));
        m.put("percent", a.length > 2 ? clamp(a[2], 0, 100) : 50L);
        LinearLayout box = shell(parent, "مقارنة_صور_قبل_بعد",
                "photo_library", "قبل / بعد", m, cb[0]);
        final Map<String, Object> st = stOf(box);
        LinearLayout body = bodyOf(st);
        CompareView view = new CompareView(body.getContext(), st);
        body.addView(view, SahlUI.lp(body, 4));
        TextView caption = label(body.getContext(), "", 13.5f,
                SahlUI.TEXT_DIM, false);
        caption.setGravity(Gravity.CENTER);
        body.addView(caption, SahlUI.lp(body, 4));
        st.put("__redraw", (Runnable) () -> {
            view.invalidate();
            caption.setText("اسحب الخط — القبل "
                    + text(st.get("percent")) + "%");
        });
        redraw(st);
        return box;
    }
    public static Object imageCompareValue(Object view) {
        return compareOut(handle(view, "مقارنة_صور_قبل_بعد",
                "قيمة_مقارنة_صور"));
    }
    public static Object setImageCompare(Object view, Object percent) {
        return setCompareState(handle(view, "مقارنة_صور_قبل_بعد",
                "عين_مقارنة_صور"), percent);
    }

    // ---------------- وسائط: منتقي فلتر ----------------
    @SuppressWarnings("unchecked")
    private static Map<String, Object> filterOut(
            Map<String, Object> m) {
        List<String> filters = (List<String>) m.get("filters");
        Map<String, Object> o = new LinkedHashMap<>();
        o.put("فلتر", filters.get((int) num(m.get("current"))));
        o.put("رقم", m.get("current"));
        o.put("شدة", m.get("intensity"));
        return o;
    }
    private static Object filterSelectState(Map<String, Object> m,
                                            Object value) {
        List<String> filters = (List<String>) m.get("filters");
        int idx = indexOf(filters, value, "فلتر");
        if (idx != num(m.get("current"))) {
            m.put("current", (long) idx);
            redraw(m);
            fire(m, filterOut(m));
        }
        return filterOut(m);
    }
    private static Object filterIntensityState(Map<String, Object> m,
                                               Object value) {
        Object next = clamp(value, 0, 100);
        if (!next.equals(m.get("intensity"))) {
            m.put("intensity", next);
            redraw(m);
            fire(m, filterOut(m));
        }
        return filterOut(m);
    }
    public static Object imageFilterPicker(ViewGroup parent,
                                           Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 3, "منتقي_فلتر_صورة");
        List<String> filters = validateFilters(a[0]);
        int current = a.length > 1
                ? indexOf(filters, a[1], "فلتر") : 0;
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("filters", filters);
        m.put("current", (long) current);
        m.put("intensity", a.length > 2 ? clamp(a[2], 0, 100) : 70L);
        LinearLayout box = shell(parent, "منتقي_فلتر_صورة",
                "palette", "فلتر الصورة", m, cb[0]);
        final Map<String, Object> st = stOf(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            List<String> list = (List<String>) st.get("filters");
            LinearLayout r = pillRow(body);
            for (int i = 0; i < list.size(); i++) {
                final int idx = i;
                addPill(r, list.get(i),
                        i == num(st.get("current")),
                        () -> filterSelectState(st, idx));
            }
            addBar(body, st, "فلتر");
            addText(body, "الشدة " + text(st.get("intensity")) + "%",
                    13.5f, SahlUI.TEXT_DIM, false);
            LinearLayout r2 = pillRow(body);
            for (int v : new int[]{25, 50, 75, 100}) {
                final int value = v;
                addPill(r2, v + "%",
                        num(st.get("intensity")) == v,
                        () -> filterIntensityState(st, value));
            }
        });
        redraw(st);
        return box;
    }
    public static Object imageFilterValue(Object view) {
        return filterOut(handle(view, "منتقي_فلتر_صورة",
                "قيمة_فلتر_صورة"));
    }
    public static Object selectImageFilter(Object view, Object value) {
        return filterSelectState(handle(view, "منتقي_فلتر_صورة",
                "اختر_فلتر_صورة"), value);
    }
    public static Object setFilterIntensity(Object view,
                                            Object value) {
        return filterIntensityState(handle(view, "منتقي_فلتر_صورة",
                "عين_شدة_فلتر"), value);
    }

    // ---------------- ذكاء: بطاقة نموذج ----------------
    private static Map<String, Object> modelOut(
            Map<String, Object> m) {
        Map<String, Object> o = new LinkedHashMap<>();
        o.put("اسم", m.get("name"));
        o.put("وصف", m.get("desc"));
        o.put("سياق", m.get("context"));
        o.put("حرارة", m.get("temperature"));
        return o;
    }
    private static Object modelTempState(Map<String, Object> m,
                                         Object value) {
        Object next = clamp(value, 0, 2);
        if (!next.equals(m.get("temperature"))) {
            m.put("temperature", next);
            redraw(m);
            fire(m, modelOut(m));
        }
        return modelOut(m);
    }
    public static Object aiModelCard(ViewGroup parent,
                                     Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 2, 4, "بطاقة_نموذج_ذكاء");
        long context = a.length > 2 ? (long) num(a[2]) : 8192;
        if (context <= 0) throw new RuntimeException(
                "بطاقة_نموذج_ذكاء سياق الرموز لازم موجب");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("name", text(a[0]));
        m.put("desc", text(a[1]));
        m.put("context", context);
        m.put("temperature", a.length > 3 ? clamp(a[3], 0, 2) : 0.7);
        LinearLayout box = shell(parent, "بطاقة_نموذج_ذكاء",
                "auto_awesome", text(a[0]), m, cb[0]);
        final Map<String, Object> st = stOf(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            addText(body, text(st.get("desc")), 14f,
                    SahlUI.TEXT_DIM, false);
            addText(body, "سياق " + text(st.get("context"))
                    + " رمز  —  الحرارة "
                    + text(st.get("temperature")),
                    14f, SahlUI.TEXT, true);
            LinearLayout r = pillRow(body);
            for (double v : new double[]{0, 0.7, 1, 1.5}) {
                final double value = v;
                addPill(r, text(norm(v)),
                        num(st.get("temperature")) == v,
                        () -> modelTempState(st, value));
            }
            addText(body, "إعدادات محلية بس — مش اتصال بخدمة ذكاء",
                    12.5f, SahlUI.TEXT_DIM, false);
        });
        redraw(st);
        return box;
    }
    public static Object aiModelValue(Object view) {
        return modelOut(handle(view, "بطاقة_نموذج_ذكاء",
                "قيمة_نموذج_ذكاء"));
    }
    public static Object setModelTemperature(Object view,
                                             Object value) {
        return modelTempState(handle(view, "بطاقة_نموذج_ذكاء",
                "عين_حرارة_نموذج"), value);
    }

    // ---------------- ذكاء: محرر طلب ----------------
    @SuppressWarnings("unchecked")
    private static String promptOut(Map<String, Object> m) {
        return text(fillPromptTemplate(m.get("template"),
                m.get("values")));
    }
    private static Object promptSetState(Map<String, Object> m,
                                         Object name, Object value) {
        String key = text(name).trim();
        if (key.isEmpty()) throw new RuntimeException(
                "عين_متغير_طلب اسم المتغير فاضي");
        Map<String, Object> values =
                (Map<String, Object>) m.get("values");
        if (!text(value).equals(values.get(key))) {
            values.put(key, text(value));
            redraw(m);
            fire(m, promptOut(m));
        }
        return promptOut(m);
    }
    public static Object aiPromptEditor(ViewGroup parent,
                                        Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "محرر_طلب_ذكاء");
        if (text(a[0]).isEmpty()) throw new RuntimeException(
                "محرر_طلب_ذكاء القالب فاضي");
        Map<String, Object> values = new LinkedHashMap<>();
        if (a.length > 1 && a[1] != null) {
            Map<String, Object> given = mapOf(a[1]);
            if (given == null) throw new RuntimeException(
                    "محرر_طلب_ذكاء المتغيرات قاموس");
            for (Map.Entry<String, Object> e : given.entrySet())
                values.put(text(e.getKey()), text(e.getValue()));
        }
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("template", text(a[0]));
        m.put("values", values);
        LinearLayout box = shell(parent, "محرر_طلب_ذكاء", "edit",
                "طلب الذكاء", m, cb[0]);
        final Map<String, Object> st = stOf(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            addText(body, "القالب: " + text(st.get("template")),
                    13.5f, SahlUI.TEXT_DIM, false);
            List<Object> vars = (List<Object>) promptVariables(
                    st.get("template"));
            Map<String, Object> vals =
                    (Map<String, Object>) st.get("values");
            for (Object varObj : vars) {
                String var = text(varObj);
                EditText field = new EditText(body.getContext());
                field.setHint(var);
                field.setText(text(vals.get(var)));
                field.setTextSize(15f * SahlUI.FONT_SCALE);
                field.setTextColor(SahlUI.TEXT);
                field.setTypeface(SahlUI.font(false));
                field.setBackground(bg(body.getContext(),
                        SahlUI.SURFACE_HIGH, 14));
                field.setPadding(dp(body.getContext(), 14),
                        dp(body.getContext(), 10),
                        dp(body.getContext(), 14),
                        dp(body.getContext(), 10));
                field.setContentDescription("متغير " + var);
                // تحديث الحالة من غير إعادة بناء الحقول أثناء الكتابة
                field.addTextChangedListener(new TextWatcher() {
                    public void beforeTextChanged(CharSequence s,
                            int start, int count, int after) {}
                    public void onTextChanged(CharSequence s,
                            int start, int before, int count) {}
                    public void afterTextChanged(Editable s) {
                        vals.put(var, s.toString());
                        Object cap = st.get("__prompt_caption");
                        if (cap instanceof TextView)
                            ((TextView) cap).setText(promptOut(st));
                        fire(st, promptOut(st));
                    }
                });
                body.addView(field, SahlUI.lp(body, 6));
            }
            TextView caption = label(body.getContext(),
                    promptOut(st), 15f, SahlUI.TEXT, true);
            st.put("__prompt_caption", caption);
            body.addView(caption, SahlUI.lp(body, 8));
            List<Object> missing = (List<Object>)
                    promptMissingState(st);
            if (!missing.isEmpty())
                addText(body, "ناقص: " + text(missing), 13f,
                        SahlUI.TEXT_DIM, false);
        });
        redraw(st);
        return box;
    }
    public static Object aiPromptValue(Object view) {
        return promptOut(handle(view, "محرر_طلب_ذكاء",
                "قيمة_طلب_ذكاء"));
    }
    public static Object setPromptVariable(Object view, Object name,
                                           Object value) {
        return promptSetState(handle(view, "محرر_طلب_ذكاء",
                "عين_متغير_طلب"), name, value);
    }
    @SuppressWarnings("unchecked")
    private static Object promptMissingState(Map<String, Object> m) {
        Map<String, Object> values =
                (Map<String, Object>) m.get("values");
        List<Object> out = new ArrayList<>();
        for (Object v : (List<Object>) promptVariables(
                m.get("template")))
            if (!values.containsKey(text(v))) out.add(v);
        return out;
    }
    public static Object promptMissingVariables(Object view) {
        return promptMissingState(handle(view, "محرر_طلب_ذكاء",
                "متغيرات_طلب_ناقصة"));
    }
    public static Object promptTemplate(Object view) {
        return handle(view, "محرر_طلب_ذكاء",
                "قالب_طلب_حالي").get("template");
    }

    // ---------------- ذكاء: مقياس ثقة ----------------
    private static Map<String, Object> confidenceOut(
            Map<String, Object> m) {
        Map<String, Object> o = new LinkedHashMap<>();
        o.put("عنوان", m.get("title"));
        o.put("نسبة", m.get("percent"));
        o.put("وصف", confidenceLevel(m.get("percent")));
        return o;
    }
    private static Object confidenceSetState(Map<String, Object> m,
                                             Object value) {
        Object next = clamp(value, 0, 100);
        if (!next.equals(m.get("percent"))) {
            m.put("percent", next);
            redraw(m);
            fire(m, confidenceOut(m));
        }
        return confidenceOut(m);
    }
    public static Object aiConfidenceMeter(ViewGroup parent,
                                           Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 2, 2, "مقياس_ثقة_ذكاء");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("title", text(a[0]));
        m.put("percent", clamp(a[1], 0, 100));
        LinearLayout box = shell(parent, "مقياس_ثقة_ذكاء",
                "security", text(a[0]), m, cb[0]);
        final Map<String, Object> st = stOf(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            addBar(body, st, "ثقة");
            addText(body, text(st.get("percent")) + "% — ثقة "
                    + text(confidenceLevel(st.get("percent"))),
                    15f, SahlUI.TEXT, true);
            LinearLayout r = pillRow(body);
            for (int v : new int[]{30, 60, 85, 97}) {
                final int value = v;
                addPill(r, v + "%",
                        num(st.get("percent")) == v,
                        () -> confidenceSetState(st, value));
            }
        });
        redraw(st);
        return box;
    }
    public static Object aiConfidenceValue(Object view) {
        return confidenceOut(handle(view, "مقياس_ثقة_ذكاء",
                "قيمة_ثقة_ذكاء"));
    }
    public static Object setAiConfidence(Object view, Object value) {
        return confidenceSetState(handle(view, "مقياس_ثقة_ذكاء",
                "عين_ثقة_ذكاء"), value);
    }
    public static Object aiConfidenceLabel(Object view) {
        return confidenceLevel(handle(view, "مقياس_ثقة_ذكاء",
                "وصف_ثقة_ذكاء").get("percent"));
    }

    // ---------------- ذكاء: قائمة أدوات ----------------
    @SuppressWarnings("unchecked")
    private static Object toolSetState(Map<String, Object> m,
                                       Object name, Object on) {
        List<Map<String, Object>> tools =
                (List<Map<String, Object>>) m.get("tools");
        int idx = indexOf(titlesOf(tools, "اسم"), name, "أداة ذكاء");
        boolean next = Boolean.TRUE.equals(on)
                || (on instanceof Number && num(on) != 0);
        if (!Boolean.valueOf(next).equals(tools.get(idx).get("مفعل"))) {
            tools.get(idx).put("مفعل", next);
            redraw(m);
            fire(m, copyList(m.get("tools")));
        }
        return copyList(m.get("tools"));
    }
    public static Object aiToolList(ViewGroup parent,
                                    Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "قائمة_أدوات_ذكاء");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("tools", validateTools(a[0]));
        LinearLayout box = shell(parent, "قائمة_أدوات_ذكاء",
                "build", "أدوات الذكاء", m, cb[0]);
        final Map<String, Object> st = stOf(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            List<Map<String, Object>> tools =
                    (List<Map<String, Object>>) st.get("tools");
            for (int i = 0; i < tools.size(); i++) {
                Map<String, Object> tool = tools.get(i);
                boolean on = Boolean.TRUE.equals(tool.get("مفعل"));
                LinearLayout r = row(body.getContext());
                r.addView(icon(body.getContext(), "build", 20,
                        on ? SahlUI.ACCENT : SahlUI.TEXT_DIM));
                LinearLayout col = new LinearLayout(
                        body.getContext());
                col.setOrientation(LinearLayout.VERTICAL);
                col.addView(label(body.getContext(),
                        text(tool.get("اسم")), 15f, SahlUI.TEXT, true));
                if (!text(tool.get("وصف")).isEmpty())
                    col.addView(label(body.getContext(),
                            text(tool.get("وصف")), 13f,
                            SahlUI.TEXT_DIM, false));
                LinearLayout.LayoutParams lp = weight();
                lp.setMarginStart(dp(body.getContext(), 8));
                r.addView(col, lp);
                TextView toggle = pill(body.getContext(),
                        on ? "مفعلة" : "مقفولة", on);
                String toolName = text(tool.get("اسم"));
                toggle.setOnClickListener(v ->
                        toolSetState(st, toolName, !on));
                r.addView(toggle);
                body.addView(r, SahlUI.lp(body, 6));
            }
        });
        redraw(st);
        return box;
    }
    public static Object aiToolsValue(Object view) {
        return copyList(handle(view, "قائمة_أدوات_ذكاء",
                "قيمة_أدوات_ذكاء").get("tools"));
    }
    @SuppressWarnings("unchecked")
    public static Object toggleAiTool(Object view, Object name) {
        Map<String, Object> m = handle(view, "قائمة_أدوات_ذكاء",
                "بدل_أداة_ذكاء");
        List<Map<String, Object>> tools =
                (List<Map<String, Object>>) m.get("tools");
        int idx = indexOf(titlesOf(tools, "اسم"), name, "أداة ذكاء");
        boolean on = Boolean.TRUE.equals(tools.get(idx).get("مفعل"));
        return toolSetState(m, name, !on);
    }
    public static Object setAiTool(Object view, Object name,
                                   Object on) {
        return toolSetState(handle(view, "قائمة_أدوات_ذكاء",
                "عين_أداة_ذكاء"), name, on);
    }
    @SuppressWarnings("unchecked")
    public static Object enabledAiTools(Object view) {
        Map<String, Object> m = handle(view, "قائمة_أدوات_ذكاء",
                "أدوات_مفعلة");
        List<Object> out = new ArrayList<>();
        for (Map<String, Object> t
                : (List<Map<String, Object>>) m.get("tools"))
            if (Boolean.TRUE.equals(t.get("مفعل")))
                out.add(t.get("اسم"));
        return out;
    }

    // ---------------- ويب: شريط روابط ----------------
    @SuppressWarnings("unchecked")
    private static Object bookmarkOpenState(Map<String, Object> m,
                                            Object value) {
        List<Map<String, Object>> links =
                (List<Map<String, Object>>) m.get("links");
        int idx = indexOf(titlesOf(links, "عنوان"), value,
                "رابط محفوظ");
        m.put("current", (long) idx);
        redraw(m);
        String url = text(links.get(idx).get("رابط"));
        fire(m, url);
        return url;
    }
    public static Object webBookmarkRail(ViewGroup parent,
                                         Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "شريط_روابط_ويب");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("links", validateLinks(a[0], 1, 24, "شريط_روابط_ويب"));
        m.put("current", -1L);
        LinearLayout box = shell(parent, "شريط_روابط_ويب",
                "language", "روابط محفوظة", m, cb[0]);
        final Map<String, Object> st = stOf(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            List<Map<String, Object>> links =
                    (List<Map<String, Object>>) st.get("links");
            LinearLayout r = pillRow(body);
            for (int i = 0; i < links.size(); i++) {
                final int idx = i;
                addPill(r, text(links.get(i).get("عنوان")),
                        i == num(st.get("current")),
                        () -> bookmarkOpenState(st, idx));
            }
            int cur = (int) num(st.get("current"));
            addText(body, cur < 0 ? "اختار رابطاً"
                    : text(links.get(cur).get("رابط")),
                    13f, SahlUI.TEXT_DIM, false);
        });
        redraw(st);
        return box;
    }
    public static Object bookmarksValue(Object view) {
        return copyList(handle(view, "شريط_روابط_ويب",
                "قيمة_روابط_ويب").get("links"));
    }
    public static Object openBookmark(Object view, Object value) {
        return bookmarkOpenState(handle(view, "شريط_روابط_ويب",
                "افتح_رابط_محفوظ"), value);
    }
    @SuppressWarnings("unchecked")
    public static Object addBookmark(Object view, Object title,
                                     Object url) {
        Map<String, Object> m = handle(view, "شريط_روابط_ويب",
                "ضف_رابط_محفوظ");
        List<Map<String, Object>> links =
                (List<Map<String, Object>>) m.get("links");
        String t = text(title).trim();
        String u = text(normalizeHttps(url));
        if (t.isEmpty()) throw new RuntimeException(
                "ضف_رابط_محفوظ العنوان فاضي");
        if (titlesOf(links, "عنوان").contains(t))
            throw new RuntimeException(
                    "رابط محفوظ موجود أصلاً «" + t + "»");
        if (u.isEmpty()) throw new RuntimeException(
                "ضف_رابط_محفوظ رابط https بس «" + text(url) + "»");
        if (links.size() >= 24) throw new RuntimeException(
                "شريط_روابط_ويب آخره 24 رابطاً");
        Map<String, Object> o = new LinkedHashMap<>();
        o.put("عنوان", t);
        o.put("رابط", u);
        links.add(o);
        redraw(m);
        fire(m, copyList(m.get("links")));
        return copyList(m.get("links"));
    }
    @SuppressWarnings("unchecked")
    public static Object currentBookmark(Object view) {
        Map<String, Object> m = handle(view, "شريط_روابط_ويب",
                "رابط_محفوظ_حالي");
        int cur = (int) num(m.get("current"));
        if (cur < 0) return "";
        List<Map<String, Object>> links =
                (List<Map<String, Object>>) m.get("links");
        return links.get(cur).get("رابط");
    }

    // ---------------- ويب: مدير تبويبات ----------------
    private static Map<String, Object> tabsOut(
            Map<String, Object> m) {
        Map<String, Object> o = new LinkedHashMap<>();
        o.put("حالي", m.get("current"));
        o.put("تبويبات", copyList(m.get("tabs")));
        return o;
    }
    @SuppressWarnings("unchecked")
    private static Object tabSelectState(Map<String, Object> m,
                                         Object value) {
        List<Map<String, Object>> tabs =
                (List<Map<String, Object>>) m.get("tabs");
        int idx = indexOf(titlesOf(tabs, "عنوان"), value, "تبويب");
        if (idx != num(m.get("current"))) {
            m.put("current", (long) idx);
            redraw(m);
            fire(m, tabsOut(m));
        }
        return tabsOut(m);
    }
    @SuppressWarnings("unchecked")
    private static Object tabCloseState(Map<String, Object> m,
                                        Object value) {
        List<Map<String, Object>> tabs =
                (List<Map<String, Object>>) m.get("tabs");
        if (tabs.size() <= 1) throw new RuntimeException(
                "اقفل_تبويب_ويب ماينفعش تقفل آخر تبويب");
        int idx = indexOf(titlesOf(tabs, "عنوان"), value, "تبويب");
        tabs.remove(idx);
        long cur = (long) num(m.get("current"));
        if (cur > idx) cur--;
        m.put("current", Math.min(cur, tabs.size() - 1));
        redraw(m);
        fire(m, tabsOut(m));
        return tabsOut(m);
    }
    public static Object webTabManager(ViewGroup parent,
                                       Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "مدير_تبويبات_ويب");
        List<Map<String, Object>> tabs = validateLinks(
                a[0], 1, 12, "مدير_تبويبات_ويب");
        int current = a.length > 1 ? indexOf(
                titlesOf(tabs, "عنوان"), a[1], "تبويب") : 0;
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("tabs", tabs);
        m.put("current", (long) current);
        LinearLayout box = shell(parent, "مدير_تبويبات_ويب",
                "apps", "التبويبات", m, cb[0]);
        final Map<String, Object> st = stOf(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            List<Map<String, Object>> list =
                    (List<Map<String, Object>>) st.get("tabs");
            LinearLayout r = pillRow(body);
            for (int i = 0; i < list.size(); i++) {
                final int idx = i;
                addPill(r, text(list.get(i).get("عنوان")),
                        i == num(st.get("current")),
                        () -> tabSelectState(st, idx));
            }
            int cur = (int) num(st.get("current"));
            addText(body, text(list.get(cur).get("رابط")),
                    13f, SahlUI.TEXT_DIM, false);
            if (list.size() > 1) {
                LinearLayout r2 = pillRow(body);
                addPill(r2, "اقفل التبويب الحالي", false,
                        () -> tabCloseState(st,
                                (int) num(st.get("current"))));
            }
            addText(body, "حالة تنقل بس — مش محرك متصفح",
                    12.5f, SahlUI.TEXT_DIM, false);
        });
        redraw(st);
        return box;
    }
    public static Object webTabsValue(Object view) {
        return tabsOut(handle(view, "مدير_تبويبات_ويب",
                "قيمة_تبويبات_ويب"));
    }
    public static Object selectWebTab(Object view, Object value) {
        return tabSelectState(handle(view, "مدير_تبويبات_ويب",
                "اختر_تبويب_ويب"), value);
    }
    @SuppressWarnings("unchecked")
    public static Object addWebTab(Object view, Object title,
                                   Object url) {
        Map<String, Object> m = handle(view, "مدير_تبويبات_ويب",
                "ضف_تبويب_ويب");
        List<Map<String, Object>> tabs =
                (List<Map<String, Object>>) m.get("tabs");
        String t = text(title).trim();
        String u = text(normalizeHttps(url));
        if (t.isEmpty()) throw new RuntimeException(
                "ضف_تبويب_ويب العنوان فاضي");
        if (titlesOf(tabs, "عنوان").contains(t))
            throw new RuntimeException(
                    "تبويب موجود أصلاً «" + t + "»");
        if (u.isEmpty()) throw new RuntimeException(
                "ضف_تبويب_ويب رابط https بس «" + text(url) + "»");
        if (tabs.size() >= 12) throw new RuntimeException(
                "مدير_تبويبات_ويب آخره 12 تبويباً");
        Map<String, Object> o = new LinkedHashMap<>();
        o.put("عنوان", t);
        o.put("رابط", u);
        tabs.add(o);
        m.put("current", (long) (tabs.size() - 1));
        redraw(m);
        fire(m, tabsOut(m));
        return tabsOut(m);
    }
    public static Object closeWebTab(Object view, Object value) {
        return tabCloseState(handle(view, "مدير_تبويبات_ويب",
                "اقفل_تبويب_ويب"), value);
    }

    // ---------------- ويب: بطاقة مقال ----------------
    private static Map<String, Object> articleOut(
            Map<String, Object> m) {
        Map<String, Object> o = new LinkedHashMap<>();
        o.put("عنوان", m.get("title"));
        o.put("مصدر", m.get("source"));
        o.put("رابط", m.get("url"));
        o.put("كلمات", m.get("words"));
        o.put("دقائق", articleReadingMinutes(m.get("words")));
        o.put("محفوظ", m.get("saved"));
        return o;
    }
    private static Object articleToggleState(Map<String, Object> m) {
        boolean next = !Boolean.TRUE.equals(m.get("saved"));
        m.put("saved", next);
        redraw(m);
        fire(m, next);
        return next;
    }
    public static Object webArticleCard(ViewGroup parent,
                                        Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 4, 4, "بطاقة_مقال_ويب");
        String url = text(normalizeHttps(a[2]));
        if (url.isEmpty()) throw new RuntimeException(
                "بطاقة_مقال_ويب رابط https بس «" + text(a[2]) + "»");
        long words = (long) num(a[3]);
        if (words <= 0) throw new RuntimeException(
                "بطاقة_مقال_ويب عدد الكلمات لازم موجب");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("title", text(a[0]));
        m.put("source", text(a[1]));
        m.put("url", url);
        m.put("words", words);
        m.put("saved", false);
        LinearLayout box = shell(parent, "بطاقة_مقال_ويب", "edit",
                text(a[0]), m, cb[0]);
        final Map<String, Object> st = stOf(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            addText(body, text(st.get("source")) + "  —  "
                    + text(articleReadingMinutes(st.get("words")))
                    + " دقيقة قراءة", 13.5f, SahlUI.TEXT_DIM, false);
            addText(body, text(st.get("url")), 13f,
                    SahlUI.TEXT_DIM, false);
            boolean saved = Boolean.TRUE.equals(st.get("saved"));
            LinearLayout r = pillRow(body);
            addPill(r, saved ? "محفوظ" : "احفظ المقال", saved,
                    () -> articleToggleState(st));
        });
        redraw(st);
        return box;
    }
    public static Object webArticleValue(Object view) {
        return articleOut(handle(view, "بطاقة_مقال_ويب",
                "قيمة_مقال_ويب"));
    }
    public static Object toggleSaveArticle(Object view) {
        return articleToggleState(handle(view, "بطاقة_مقال_ويب",
                "بدل_حفظ_مقال"));
    }
    public static Object isArticleSaved(Object view) {
        return handle(view, "بطاقة_مقال_ويب",
                "هل_مقال_محفوظ").get("saved");
    }

    // ---------------- ويب: مؤشر تحميل ----------------
    private static Map<String, Object> downloadOut(
            Map<String, Object> m) {
        Map<String, Object> o = new LinkedHashMap<>();
        o.put("اسم", m.get("name"));
        o.put("نسبة", m.get("percent"));
        o.put("حالة", m.get("state"));
        return o;
    }
    private static Object downloadSetState(Map<String, Object> m,
                                           Object percent,
                                           String state) {
        if (!percent.equals(m.get("percent"))
                || !state.equals(text(m.get("state")))) {
            m.put("percent", percent);
            m.put("state", state);
            redraw(m);
            fire(m, downloadOut(m));
        }
        return downloadOut(m);
    }
    public static Object webDownloadIndicator(ViewGroup parent,
                                              Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 3, "مؤشر_تحميل_ويب");
        Object percent = a.length > 1 ? clamp(a[1], 0, 100) : 0L;
        String state = a.length > 2 ? text(a[2]) : "جاري";
        if (!Arrays.asList("جاري", "متوقف", "مكتمل", "فشل")
                .contains(state))
            throw new RuntimeException(
                    "مؤشر_تحميل_ويب الحالة: جاري/متوقف/مكتمل/فشل");
        if (num(percent) >= 100) state = "مكتمل";
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("name", text(a[0]));
        m.put("percent", percent);
        m.put("state", state);
        LinearLayout box = shell(parent, "مؤشر_تحميل_ويب",
                "download", text(a[0]), m, cb[0]);
        final Map<String, Object> st = stOf(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            addBar(body, st, "تحميل");
            addText(body, text(st.get("percent")) + "% — "
                    + text(st.get("state")), 14.5f, SahlUI.TEXT, true);
            LinearLayout r = pillRow(body);
            if ("جاري".equals(text(st.get("state")))) {
                addPill(r, "+10%", true, () ->
                        downloadUpdateState(st,
                                num(st.get("percent")) + 10));
                addPill(r, "إيقاف", false, () ->
                        downloadSetState(st, st.get("percent"),
                                "متوقف"));
            } else if ("متوقف".equals(text(st.get("state")))) {
                addPill(r, "استئناف", true, () ->
                        downloadSetState(st, st.get("percent"),
                                "جاري"));
            }
            addText(body, "حالة معروضة بس — مش تنزيل فعلي",
                    12.5f, SahlUI.TEXT_DIM, false);
        });
        redraw(st);
        return box;
    }
    private static Object downloadUpdateState(Map<String, Object> m,
                                              Object percent) {
        String state = text(m.get("state"));
        if ("مكتمل".equals(state) || "فشل".equals(state))
            throw new RuntimeException(
                    "حدث_تحميل_ويب التحميل " + state + " أصلاً");
        Object next = clamp(percent, 0, 100);
        return downloadSetState(m, next,
                num(next) >= 100 ? "مكتمل" : state);
    }
    public static Object webDownloadValue(Object view) {
        return downloadOut(handle(view, "مؤشر_تحميل_ويب",
                "قيمة_تحميل_ويب"));
    }
    public static Object updateWebDownload(Object view,
                                           Object percent) {
        return downloadUpdateState(handle(view, "مؤشر_تحميل_ويب",
                "حدث_تحميل_ويب"), percent);
    }
    public static Object pauseWebDownload(Object view) {
        Map<String, Object> m = handle(view, "مؤشر_تحميل_ويب",
                "اوقف_تحميل_ويب");
        if (!"جاري".equals(text(m.get("state"))))
            throw new RuntimeException(
                    "اوقف_تحميل_ويب بيوقف تحميل جاري بس");
        return downloadSetState(m, m.get("percent"), "متوقف");
    }
    public static Object resumeWebDownload(Object view) {
        Map<String, Object> m = handle(view, "مؤشر_تحميل_ويب",
                "استأنف_تحميل_ويب");
        if (!"متوقف".equals(text(m.get("state"))))
            throw new RuntimeException(
                    "استأنف_تحميل_ويب بيستأنف تحميل متوقف بس");
        return downloadSetState(m, m.get("percent"), "جاري");
    }
    public static Object failWebDownload(Object view) {
        Map<String, Object> m = handle(view, "مؤشر_تحميل_ويب",
                "افشل_تحميل_ويب");
        if ("مكتمل".equals(text(m.get("state"))))
            throw new RuntimeException(
                    "افشل_تحميل_ويب التحميل مكتمل أصلاً");
        return downloadSetState(m, m.get("percent"), "فشل");
    }

    public static Object waveEComponents() {
        return new ArrayList<>(Arrays.asList(
                "لوحة_نقاط_لعبة", "شريط_حياة_لعبة",
                "خريطة_مستوى_لعبة", "عصا_تحكم_افتراضية",
                "شريط_ترجمة_فيديو", "قص_صوت_تفاعلي",
                "مقارنة_صور_قبل_بعد", "منتقي_فلتر_صورة",
                "بطاقة_نموذج_ذكاء", "محرر_طلب_ذكاء",
                "مقياس_ثقة_ذكاء", "قائمة_أدوات_ذكاء",
                "شريط_روابط_ويب", "مدير_تبويبات_ويب",
                "بطاقة_مقال_ويب", "مؤشر_تحميل_ويب"));
    }
}
