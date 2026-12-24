package com.sahl.runtime;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.RippleDrawable;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.HorizontalScrollView;
import android.widget.LinearLayout;
import android.widget.TextView;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * موجة G — صحة ومال ودراسة وسفر: حلقة نشاط ومتتبع ماء
 * ومؤقت تنفس وسجل مزاج، مخطط ميزانية ومتتبع ادخار وقائمة
 * فواتير ومحول عملات، بطاقات مراجعة وجلسة تركيز وخطة
 * مذاكرة واختبار قصير، خط سير وقائمة حزم وبطاقة صعود
 * ومحول وحدات. نفس دلالات sahl_lang/wave_g.py.
 * حدود صادقة: النشاط والماء والمزاج أعداد من التطبيق مش
 * قياس حساسات ولا نصيحة طبية؛ التنفس والتركيز تقدمان
 * بأزرار مش عدّاد خلفي؛ الميزانية والادخار والفواتير
 * حسابات محلية مش حساب بنكي؛ أسعار العملات من التطبيق
 * مش سعر حي؛ بطاقة الصعود عرض بيانات مش تذكرة فعلية.
 */
public final class SahlWaveG {
    private SahlWaveG() {}

    private static final int[] PALETTE = {
        0xFF256B57, 0xFF4E8A74, 0xFF8A6D3B,
        0xFF2C6E7F, 0xFF7FB894, 0xFFB08968,
        0xFF5B7A6F, 0xFF9C7B54};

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
    private static Object clamp(Object value, double lo, double hi) {
        if (lo > hi) { double t = lo; lo = hi; hi = t; }
        return norm(Math.max(lo, Math.min(hi, num(value))));
    }
    private static Object round1(double v) {
        return norm(Math.floor(v * 10 + 0.5) / 10);
    }
    private static Object round2(double v) {
        return norm(v >= 0 ? Math.floor(v * 100 + 0.5) / 100
                : -Math.floor(-v * 100 + 0.5) / 100);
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
            if (kind.equals(m.get("__ui_g"))) return m;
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
    private static LinearLayout shell(ViewGroup parent, String kind,
                                      String iconName, String title,
                                      Map<String, Object> m,
                                      Object cb) {
        Context c = parent.getContext();
        LinearLayout box = card(parent);
        Map<String, Object> st = state(box);
        st.putAll(m);
        st.put("__ui_g", kind);
        st.put("__cb", cb);
        m.clear();
        m.putAll(st);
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
    private static void addRow(LinearLayout body, String iconName,
                               String title, String value,
                               int color, Runnable onTap) {
        Context c = body.getContext();
        LinearLayout r = row(c);
        r.addView(icon(c, iconName, 20, color));
        TextView name = label(c, title, 14.5f, SahlUI.TEXT, false);
        LinearLayout.LayoutParams lp = weight();
        lp.setMarginStart(dp(c, 8));
        r.addView(name, lp);
        if (value != null && !value.isEmpty())
            r.addView(label(c, value, 13.5f, SahlUI.ACCENT, true));
        r.setMinimumHeight(dp(c, 48));
        r.setContentDescription(title);
        if (onTap != null) {
            r.setClickable(true);
            r.setFocusable(true);
            r.setOnClickListener(v -> onTap.run());
        }
        body.addView(r, SahlUI.lp(body, 2));
    }

    // ---------------- دوال نقية (مفسر = Java بالحرف) ----------------
    public static Object goalPercent(Object current, Object goal) {
        double g = num(goal);
        if (g <= 0) return 0L;
        double pct = Math.max(0, Math.min(100, num(current) / g * 100));
        return round1(pct);
    }
    public static Object moodLabel(Object score) {
        double s = num(score);
        if (s < 1.5) return "متعب";
        if (s < 2.5) return "هادي";
        if (s < 3.5) return "عادي";
        if (s < 4.5) return "كويس";
        return "ممتاز";
    }
    public static Object breathingPhaseAt(Object seconds) {
        return breathingPhaseAt(seconds, 4, 4, 6);
    }
    public static Object breathingPhaseAt(Object seconds,
                                          Object inhale) {
        return breathingPhaseAt(seconds, inhale, 4, 6);
    }
    public static Object breathingPhaseAt(Object seconds,
                                          Object inhale, Object hold) {
        return breathingPhaseAt(seconds, inhale, hold, 6);
    }
    public static Object breathingPhaseAt(Object seconds,
            Object inhale, Object hold, Object exhale) {
        double inh = Math.max(1, num(inhale));
        double hld = Math.max(0, num(hold));
        double exh = Math.max(1, num(exhale));
        double cycle = inh + hld + exh;
        double at = num(seconds) % cycle;
        if (at < 0) at += cycle;
        if (at < inh) return "شهيق";
        if (at < inh + hld) return "حبس";
        return "زفير";
    }
    public static Object currencyConvertRate(Object amount,
            Object fromRate, Object toRate) {
        double dst = num(toRate);
        if (num(fromRate) <= 0 || dst <= 0) return 0L;
        return round2(num(amount) * num(fromRate) / dst);
    }
    public static Object quizScorePercent(Object correct,
                                          Object total) {
        double t = num(total);
        if (t <= 0) return 0L;
        return round1(Math.max(0, Math.min(100,
                num(correct) / t * 100)));
    }
    public static Object boardingStatus(Object minutesLeft) {
        double m = num(minutesLeft);
        if (m <= 0) return "مغلق";
        if (m <= 15) return "نداء أخير";
        if (m <= 45) return "الصعود قريب";
        return "الصعود مفتوح";
    }
    public static Object travelUnitConvert(Object kind, Object value) {
        String k = text(kind).trim();
        double v = num(value);
        double out;
        switch (k) {
            case "كم_ميل": out = v * 0.621371; break;
            case "ميل_كم": out = v * 1.609344; break;
            case "كجم_رطل": out = v * 2.204623; break;
            case "رطل_كجم": out = v * 0.453592; break;
            case "مئوي_فهرنهايت": out = v * 9 / 5 + 32; break;
            case "فهرنهايت_مئوي": out = (v - 32) * 5 / 9; break;
            case "كم_ساعة_ميل_ساعة": out = v * 0.621371; break;
            case "ميل_ساعة_كم_ساعة": out = v * 1.609344; break;
            case "لتر_جالون": out = v * 0.264172; break;
            case "جالون_لتر": out = v * 3.785412; break;
            case "متر_قدم": out = v * 3.28084; break;
            case "قدم_متر": out = v * 0.3048; break;
            default: return 0L;
        }
        return round2(out);
    }
    public static Object waveGComponents() {
        return new ArrayList<>(Arrays.asList(
                "حلقة_نشاط_يومي", "متتبع_ماء_يومي",
                "مؤقت_تنفس_هادي", "سجل_مزاج_يومي",
                "مخطط_ميزانية_شهرية", "متتبع_ادخار_هدف",
                "قائمة_فواتير_شهرية", "محول_عملات_سريع",
                "بطاقات_مراجعة_دراسية", "جلسة_تركيز_دراسية",
                "خطة_مذاكرة_أسبوعية", "اختبار_قصير_تفاعلي",
                "خط_سير_رحلة_يومي", "قائمة_حزم_سفر",
                "بطاقة_صعود_طائرة", "محول_وحدات_سفر"));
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
    /** حقول: كل حقل {عربي، إنجليزي، نوع num/bool/text}. */
    private static List<Map<String, Object>> titled(
            Object value, int lo, int hi, String label,
            String[][] fields) {
        List<Map<String, Object>> out = new ArrayList<>();
        List<String> titles = new ArrayList<>();
        for (Object item : items(value, lo, hi, label)) {
            Map<String, Object> m = mapOf(item);
            List<Object> pair = listOf(item);
            String title;
            Object[] raw = new Object[fields.length];
            if (m != null) {
                title = text(getAny(m, "عنوان", "title"));
                for (int i = 0; i < fields.length; i++)
                    raw[i] = getAny(m, fields[i][0], fields[i][1]);
            } else if (pair != null && !pair.isEmpty()) {
                title = text(pair.get(0));
                for (int i = 0; i < fields.length; i++)
                    raw[i] = pair.size() > i + 1 ? pair.get(i + 1) : null;
            } else throw new RuntimeException(
                    "عنصر " + label + " لازم قاموس أو قائمة");
            if (title.isEmpty() || titles.contains(title))
                throw new RuntimeException("عنصر " + label
                        + " من غير عنوان أو عنوانه مكرر");
            titles.add(title);
            Map<String, Object> clean = new LinkedHashMap<>();
            clean.put("عنوان", title);
            for (int i = 0; i < fields.length; i++) {
                if ("bool".equals(fields[i][2]))
                    clean.put(fields[i][0],
                            raw[i] != null && Boolean.TRUE.equals(raw[i])
                                    || raw[i] instanceof Number
                                    && num(raw[i]) != 0);
                else if ("text".equals(fields[i][2]))
                    clean.put(fields[i][0], text(raw[i]));
                else clean.put(fields[i][0], norm(num(raw[i])));
            }
            out.add(clean);
        }
        return out;
    }
    private static List<Map<String, Object>> validateMoodDays(
            Object v) {
        List<Map<String, Object>> out = titled(v, 1, 14,
                "سجل_مزاج_يومي",
                new String[][]{{"مزاج", "mood", "num"}});
        for (Map<String, Object> r : out) {
            double s = num(r.get("مزاج"));
            if (s < 1 || s > 5) throw new RuntimeException(
                    "مزاج اليوم لازم من 1 لـ5");
            r.put("مزاج", (long) s);
        }
        return out;
    }
    private static List<Map<String, Object>> validateBudgetItems(
            Object v) {
        List<Map<String, Object>> out = titled(v, 1, 20,
                "مخطط_ميزانية_شهرية", new String[][]{
                        {"حد", "limit", "num"},
                        {"مصروف", "spent", "num"}});
        for (Map<String, Object> r : out) {
            if (num(r.get("حد")) <= 0) throw new RuntimeException(
                    "حد بند الميزانية «" + text(r.get("عنوان"))
                            + "» لازم موجب");
            if (num(r.get("مصروف")) < 0) throw new RuntimeException(
                    "مصروف بند الميزانية «" + text(r.get("عنوان"))
                            + "» ماينفعش سالب");
        }
        return out;
    }
    private static List<Map<String, Object>> validateBills(Object v) {
        List<Map<String, Object>> out = titled(v, 1, 30,
                "قائمة_فواتير_شهرية", new String[][]{
                        {"مبلغ", "amount", "num"},
                        {"يوم", "day", "num"},
                        {"مدفوعة", "paid", "bool"}});
        for (Map<String, Object> r : out) {
            if (num(r.get("مبلغ")) < 0) throw new RuntimeException(
                    "مبلغ فاتورة «" + text(r.get("عنوان"))
                            + "» ماينفعش سالب");
            long day = num(r.get("يوم")) != 0
                    ? (long) num(r.get("يوم")) : 1;
            if (day < 1 || day > 31) throw new RuntimeException(
                    "يوم استحقاق فاتورة «" + text(r.get("عنوان"))
                            + "» من 1 لـ31");
            r.put("يوم", day);
        }
        return out;
    }
    private static List<Map<String, Object>> validateCurrencies(
            Object v) {
        List<Map<String, Object>> out = new ArrayList<>();
        List<String> codes = new ArrayList<>();
        for (Object item : items(v, 2, 20, "محول_عملات_سريع")) {
            Map<String, Object> m = mapOf(item);
            List<Object> pair = listOf(item);
            String code;
            double rate;
            if (m != null) {
                code = text(getAny(m, "رمز", "code")).trim();
                rate = num(getAny(m, "سعر", "rate"));
            } else if (pair != null && pair.size() >= 2) {
                code = text(pair.get(0)).trim();
                rate = num(pair.get(1));
            } else throw new RuntimeException(
                    "عنصر عملة لازم {رمز، سعر}");
            if (code.isEmpty() || codes.contains(code))
                throw new RuntimeException(
                        "عملة من غير رمز أو رمزها مكرر");
            if (rate <= 0) throw new RuntimeException(
                    "سعر عملة «" + code + "» لازم موجب");
            codes.add(code);
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("رمز", code);
            o.put("سعر", norm(rate));
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateFlashcards(
            Object v) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Object item : items(v, 1, 100,
                "بطاقات_مراجعة_دراسية")) {
            Map<String, Object> m = mapOf(item);
            List<Object> pair = listOf(item);
            String q, a;
            if (m != null) {
                q = text(getAny(m, "سؤال", "question"));
                a = text(getAny(m, "جواب", "answer"));
            } else if (pair != null && pair.size() >= 2) {
                q = text(pair.get(0));
                a = text(pair.get(1));
            } else throw new RuntimeException(
                    "بطاقة مراجعة لازم {سؤال، جواب}");
            if (q.isEmpty() || a.isEmpty()) throw new RuntimeException(
                    "بطاقة مراجعة سؤالها أو جوابها فاضي");
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("سؤال", q);
            o.put("جواب", a);
            o.put("معروفة", false);
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateStudyPlan(
            Object v) {
        List<Map<String, Object>> out = titled(v, 1, 20,
                "خطة_مذاكرة_أسبوعية", new String[][]{
                        {"هدف", "goal", "num"},
                        {"منجز", "done", "num"}});
        for (Map<String, Object> r : out) {
            if (num(r.get("هدف")) <= 0) throw new RuntimeException(
                    "هدف مادة «" + text(r.get("عنوان")) + "» لازم موجب");
            if (num(r.get("منجز")) < 0) throw new RuntimeException(
                    "منجز مادة «" + text(r.get("عنوان"))
                            + "» ماينفعش سالب");
        }
        return out;
    }
    private static List<Map<String, Object>> validateQuiz(Object v) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Object item : items(v, 1, 50, "اختبار_قصير_تفاعلي")) {
            Map<String, Object> m = mapOf(item);
            List<Object> pair = listOf(item);
            String q;
            Object optsRaw, correctRaw;
            if (m != null) {
                q = text(getAny(m, "سؤال", "question"));
                optsRaw = getAny(m, "خيارات", "options");
                correctRaw = getAny(m, "صحيح", "correct");
            } else if (pair != null && pair.size() >= 3) {
                q = text(pair.get(0));
                optsRaw = pair.get(1);
                correctRaw = pair.get(2);
            } else throw new RuntimeException(
                    "سؤال اختبار لازم {سؤال، خيارات، صحيح}");
            if (q.isEmpty()) throw new RuntimeException(
                    "سؤال اختبار قصير فاضي");
            List<Object> opts = listOf(optsRaw);
            if (opts == null || opts.size() < 2 || opts.size() > 6)
                throw new RuntimeException(
                        "سؤال الاختبار بياخد من 2 لـ6 خيارات");
            List<Object> options = new ArrayList<>();
            for (Object o : opts) {
                String t = text(o);
                if (t.isEmpty() || options.contains(t))
                    throw new RuntimeException(
                            "خيارات الاختبار فاضية أو مكررة");
                options.add(t);
            }
            int idx = correctRaw instanceof String
                    && options.contains(correctRaw)
                    ? options.indexOf(correctRaw)
                    : (int) num(correctRaw);
            if (idx < 0 || idx >= options.size())
                throw new RuntimeException(
                        "رقم الإجابة الصحيحة بره خيارات السؤال");
            Map<String, Object> o = new LinkedHashMap<>();
            o.put("سؤال", q);
            o.put("خيارات", options);
            o.put("صحيح", (long) idx);
            out.add(o);
        }
        return out;
    }
    private static List<Map<String, Object>> validateItinerary(
            Object v) {
        List<Map<String, Object>> out = titled(v, 1, 30,
                "خط_سير_رحلة_يومي", new String[][]{
                        {"وقت", "time", "text"},
                        {"مدة", "minutes", "num"}});
        for (Map<String, Object> r : out) {
            if (num(r.get("مدة")) < 0) throw new RuntimeException(
                    "مدة محطة «" + text(r.get("عنوان"))
                            + "» ماينفعش سالبة");
            r.put("مكتملة", false);
        }
        return out;
    }
    private static List<Map<String, Object>> validatePacking(
            Object v) {
        List<Map<String, Object>> out = titled(v, 1, 60,
                "قائمة_حزم_سفر", new String[][]{
                        {"فئة", "category", "text"},
                        {"محزوم", "packed", "bool"}});
        for (Map<String, Object> r : out)
            if (text(r.get("فئة")).isEmpty()) r.put("فئة", "عام");
        return out;
    }

    // ---------------- عروض Canvas ----------------
    /** شريط نسبة: بيقرأ percent من الحالة أو current/goal. */
    private static final class BarView extends View {
        private final Map<String, Object> m;
        private final String desc;
        BarView(Context c, Map<String, Object> state, String desc) {
            super(c);
            this.m = state;
            this.desc = desc;
            setContentDescription(desc);
        }
        @Override protected void onMeasure(int w, int h) {
            int width = MeasureSpec.getSize(w);
            if (width <= 0) width = dp(getContext(), 320);
            setMeasuredDimension(width, dp(getContext(), 30));
        }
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
            double pct = m.containsKey("percent")
                    ? num(m.get("percent"))
                    : num(goalPercent(m.get("current"), m.get("goal")));
            float x2 = pad + (float) (w
                    * Math.max(0, Math.min(100, pct)) / 100);
            if (x2 > pad) {
                p.setColor(pct >= 100 ? PALETTE[0]
                        : pct >= 50 ? PALETTE[1] : PALETTE[2]);
                canvas.drawRoundRect(new RectF(pad, top,
                        Math.max(pad + dp(c, 8), x2), top + height),
                        dp(c, 7), dp(c, 7), p);
            }
        }
    }
    private static BarView addBar(LinearLayout body,
                                  Map<String, Object> m, String desc) {
        BarView v = new BarView(body.getContext(), m, desc);
        body.addView(v, SahlUI.lp(body, 6));
        return v;
    }
    /** حلقة نشاط: قوس نسبة وعدد في الوسط. */
    private static final class RingView extends View {
        private final Map<String, Object> m;
        RingView(Context c, Map<String, Object> state) {
            super(c);
            this.m = state;
            setContentDescription("حلقة نشاط يومي");
        }
        @Override protected void onMeasure(int w, int h) {
            int width = MeasureSpec.getSize(w);
            if (width <= 0) width = dp(getContext(), 320);
            setMeasuredDimension(width, dp(getContext(), 170));
        }
        @Override protected void onDraw(Canvas canvas) {
            super.onDraw(canvas);
            Context c = getContext();
            Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
            float cx = getWidth() / 2f, cy = getHeight() / 2f;
            float r = Math.min(cx, cy) - dp(c, 18);
            RectF oval = new RectF(cx - r, cy - r, cx + r, cy + r);
            p.setStyle(Paint.Style.STROKE);
            p.setStrokeCap(Paint.Cap.ROUND);
            p.setStrokeWidth(dp(c, 16));
            p.setColor(SahlUI.SURFACE_HIGH);
            canvas.drawArc(oval, 0, 360, false, p);
            double pct = num(goalPercent(m.get("current"),
                    m.get("goal")));
            p.setColor(pct >= 100 ? PALETTE[0] : PALETTE[1]);
            canvas.drawArc(oval, -90, (float) (360 * pct / 100),
                    false, p);
            p.setStyle(Paint.Style.FILL);
            p.setColor(SahlUI.TEXT);
            p.setTextAlign(Paint.Align.CENTER);
            p.setTextSize(dp(c, 22));
            canvas.drawText(text(m.get("current")), cx,
                    cy + dp(c, 2), p);
            p.setColor(SahlUI.TEXT_DIM);
            p.setTextSize(dp(c, 13));
            canvas.drawText("من " + text(m.get("goal")) + "  ("
                    + text(norm(pct)) + "%)", cx, cy + dp(c, 24), p);
        }
    }
    /** دائرة تنفس: بتكبر في الشهيق وتصغر في الزفير. */
    private static final class BreathView extends View {
        private final Map<String, Object> m;
        BreathView(Context c, Map<String, Object> state) {
            super(c);
            this.m = state;
            setContentDescription("مؤقت تنفس هادي");
            setClickable(true);
            setFocusable(true);
        }
        @Override protected void onMeasure(int w, int h) {
            int width = MeasureSpec.getSize(w);
            if (width <= 0) width = dp(getContext(), 320);
            setMeasuredDimension(width, dp(getContext(), 170));
        }
        @Override protected void onDraw(Canvas canvas) {
            super.onDraw(canvas);
            Context c = getContext();
            long inh = (long) num(m.get("inhale"));
            long hold = (long) num(m.get("hold"));
            long exh = (long) num(m.get("exhale"));
            long cycle = Math.max(1, inh + hold + exh);
            long at = (long) num(m.get("seconds")) % cycle;
            double scale;
            String phase;
            if (at < inh) {
                scale = 0.55 + 0.45 * at / Math.max(1, inh);
                phase = "شهيق";
            } else if (at < inh + hold) {
                scale = 1.0;
                phase = "حبس";
            } else {
                scale = 1.0 - 0.45 * (at - inh - hold)
                        / Math.max(1, exh);
                phase = "زفير";
            }
            Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
            float cx = getWidth() / 2f, cy = getHeight() / 2f;
            float r = (Math.min(cx, cy) - dp(c, 16)) * (float) scale;
            p.setStyle(Paint.Style.FILL);
            p.setColor(PALETTE[1]);
            canvas.drawCircle(cx, cy, r, p);
            p.setColor(Color.WHITE);
            p.setTextAlign(Paint.Align.CENTER);
            p.setTextSize(dp(c, 18));
            canvas.drawText(phase, cx, cy + dp(c, 6), p);
        }
    }
    /** أعمدة مزاج الأسبوع: عمود لكل يوم بارتفاع درجته. */
    private static final class MoodView extends View {
        private final Map<String, Object> m;
        MoodView(Context c, Map<String, Object> state) {
            super(c);
            this.m = state;
            setContentDescription("سجل مزاج يومي");
        }
        @Override protected void onMeasure(int w, int h) {
            int width = MeasureSpec.getSize(w);
            if (width <= 0) width = dp(getContext(), 320);
            setMeasuredDimension(width, dp(getContext(), 130));
        }
        @SuppressWarnings("unchecked")
        @Override protected void onDraw(Canvas canvas) {
            super.onDraw(canvas);
            Context c = getContext();
            List<Map<String, Object>> days =
                    (List<Map<String, Object>>) m.get("days");
            Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
            float pad = dp(c, 8);
            float slot = (getWidth() - pad * 2)
                    / Math.max(1, days.size());
            float base = getHeight() - dp(c, 26);
            float maxH = getHeight() - dp(c, 46);
            p.setTextAlign(Paint.Align.CENTER);
            for (int i = 0; i < days.size(); i++) {
                double score = num(days.get(i).get("مزاج"));
                float h = (float) (maxH * score / 5);
                float x = pad + slot * i + slot * 0.2f;
                float bw = slot * 0.6f;
                p.setStyle(Paint.Style.FILL);
                p.setColor(PALETTE[i % PALETTE.length]);
                canvas.drawRoundRect(new RectF(x, base - h,
                        x + bw, base), dp(c, 6), dp(c, 6), p);
                p.setColor(SahlUI.TEXT_DIM);
                p.setTextSize(dp(c, 11));
                canvas.drawText(text(days.get(i).get("عنوان")),
                        x + bw / 2, base + dp(c, 16), p);
            }
        }
    }

    // ---------------- صحة: حلقة نشاط ----------------
    private static Map<String, Object> activityOut(
            Map<String, Object> m) {
        Map<String, Object> o = new LinkedHashMap<>();
        o.put("عنوان", m.get("title"));
        o.put("حالي", m.get("current"));
        o.put("هدف", m.get("goal"));
        o.put("نسبة", goalPercent(m.get("current"), m.get("goal")));
        o.put("باقي", norm(Math.max(0,
                num(m.get("goal")) - num(m.get("current")))));
        return o;
    }
    private static Object activitySetState(Map<String, Object> m,
                                           Object value) {
        Object next = clamp(value, 0, num(m.get("goal")) * 10);
        if (!next.equals(m.get("current"))) {
            m.put("current", next);
            redraw(m);
            fire(m, activityOut(m));
        }
        return activityOut(m);
    }
    public static Object dailyActivityRing(ViewGroup parent,
                                           Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 3, 3, "حلقة_نشاط_يومي");
        if (num(a[2]) <= 0) throw new RuntimeException(
                "حلقة_نشاط_يومي الهدف لازم موجب");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("title", text(a[0]));
        m.put("goal", norm(num(a[2])));
        m.put("current", clamp(a[1], 0, num(a[2]) * 10));
        LinearLayout box = shell(parent, "حلقة_نشاط_يومي",
                "bolt", text(a[0]), m, cb[0]);
        final Map<String, Object> st = stOf(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            body.addView(new RingView(body.getContext(), st),
                    SahlUI.lp(body, 4));
            addText(body, num(st.get("current")) >= num(st.get("goal"))
                    ? "اكتمل هدف اليوم" : "باقي "
                    + text(activityOut(st).get("باقي")) + " للهدف",
                    13.5f, SahlUI.TEXT_DIM, false);
            LinearLayout r = pillRow(body);
            addPill(r, "+500", true, () -> activitySetState(st,
                    num(st.get("current")) + 500));
            addPill(r, "+1000", false, () -> activitySetState(st,
                    num(st.get("current")) + 1000));
            addPill(r, "صفر", false,
                    () -> activitySetState(st, 0));
        });
        redraw(st);
        return box;
    }
    public static Object dailyActivityValue(Object view) {
        return activityOut(handle(view, "حلقة_نشاط_يومي",
                "قيمة_نشاط_يومي"));
    }
    public static Object setDailyActivity(Object view, Object value) {
        return activitySetState(handle(view, "حلقة_نشاط_يومي",
                "عين_نشاط_يومي"), value);
    }
    public static Object addDailyActivity(Object view, Object delta) {
        Map<String, Object> m = handle(view, "حلقة_نشاط_يومي",
                "زود_نشاط_يومي");
        return activitySetState(m, num(m.get("current")) + num(delta));
    }
    public static Object dailyActivityPercent(Object view) {
        Map<String, Object> m = handle(view, "حلقة_نشاط_يومي",
                "نسبة_نشاط_يومي");
        return goalPercent(m.get("current"), m.get("goal"));
    }
    public static Object dailyActivityRemaining(Object view) {
        return activityOut(handle(view, "حلقة_نشاط_يومي",
                "باقي_نشاط_يومي")).get("باقي");
    }
    public static Object isActivityComplete(Object view) {
        Map<String, Object> m = handle(view, "حلقة_نشاط_يومي",
                "هل_اكتمل_نشاط");
        return num(m.get("current")) >= num(m.get("goal"));
    }

    // ---------------- صحة: متتبع ماء ----------------
    private static Map<String, Object> waterOut(
            Map<String, Object> m) {
        Map<String, Object> o = new LinkedHashMap<>();
        o.put("أكواب", m.get("cups"));
        o.put("هدف", m.get("goal"));
        o.put("حجم_كوب", m.get("cup"));
        o.put("مل", (long) (num(m.get("cups")) * num(m.get("cup"))));
        o.put("نسبة", goalPercent(m.get("cups"), m.get("goal")));
        return o;
    }
    private static Object waterSetState(Map<String, Object> m,
                                        Object cups) {
        long next = Math.max(0, Math.min(
                (long) num(m.get("goal")) * 3, (long) num(cups)));
        if (next != (long) num(m.get("cups"))) {
            m.put("cups", next);
            m.put("percent", goalPercent(next, m.get("goal")));
            redraw(m);
            fire(m, waterOut(m));
        }
        return waterOut(m);
    }
    public static Object dailyWaterTracker(ViewGroup parent,
                                           Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 0, 3, "متتبع_ماء_يومي");
        long goal = a.length > 0 ? (long) num(a[0]) : 8;
        long cup = a.length > 1 ? (long) num(a[1]) : 250;
        long cups = a.length > 2 ? (long) num(a[2]) : 0;
        if (goal <= 0 || goal > 40) throw new RuntimeException(
                "متتبع_ماء_يومي هدف الأكواب من 1 لـ40");
        if (cup <= 0 || cup > 2000) throw new RuntimeException(
                "متتبع_ماء_يومي حجم الكوب بالمل من 1 لـ2000");
        cups = Math.max(0, Math.min(goal * 3, cups));
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("goal", goal);
        m.put("cup", cup);
        m.put("cups", cups);
        m.put("percent", goalPercent(cups, goal));
        LinearLayout box = shell(parent, "متتبع_ماء_يومي",
                "favorite", "ماء اليوم", m, cb[0]);
        final Map<String, Object> st = stOf(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            addBar(body, st, "ماء اليوم");
            addText(body, text(st.get("cups")) + " / "
                    + text(st.get("goal")) + " أكواب  ("
                    + text(waterOut(st).get("مل")) + " مل)",
                    14f, SahlUI.TEXT, true);
            LinearLayout r = pillRow(body);
            addPill(r, "اشرب كوب", true, () -> waterSetState(st,
                    num(st.get("cups")) + 1));
            addPill(r, "نقص كوب", false, () -> waterSetState(st,
                    num(st.get("cups")) - 1));
            addPill(r, "صفر", false, () -> waterSetState(st, 0));
        });
        redraw(st);
        return box;
    }
    public static Object dailyWaterValue(Object view) {
        return waterOut(handle(view, "متتبع_ماء_يومي",
                "قيمة_ماء_يومي"));
    }
    public static Object drinkWaterCup(Object view) {
        return drinkWaterCup(view, 1);
    }
    public static Object drinkWaterCup(Object view, Object count) {
        Map<String, Object> m = handle(view, "متتبع_ماء_يومي",
                "اشرب_كوب_ماء");
        if (num(count) <= 0) throw new RuntimeException(
                "اشرب_كوب_ماء العدد لازم موجب");
        return waterSetState(m, num(m.get("cups")) + num(count));
    }
    public static Object setWaterCups(Object view, Object cups) {
        return waterSetState(handle(view, "متتبع_ماء_يومي",
                "عين_اكواب_ماء"), cups);
    }
    public static Object resetDailyWater(Object view) {
        return waterSetState(handle(view, "متتبع_ماء_يومي",
                "صفر_ماء_يومي"), 0);
    }
    public static Object dailyWaterPercent(Object view) {
        Map<String, Object> m = handle(view, "متتبع_ماء_يومي",
                "نسبة_ماء_يومي");
        return goalPercent(m.get("cups"), m.get("goal"));
    }

    // ---------------- صحة: مؤقت تنفس ----------------
    private static long breathingTotal(Map<String, Object> m) {
        return (long) ((num(m.get("inhale")) + num(m.get("hold"))
                + num(m.get("exhale"))) * num(m.get("cycles")));
    }
    private static Map<String, Object> breathingOut(
            Map<String, Object> m) {
        long cycleLen = (long) (num(m.get("inhale"))
                + num(m.get("hold")) + num(m.get("exhale")));
        long seconds = (long) num(m.get("seconds"));
        boolean done = seconds >= breathingTotal(m);
        Map<String, Object> o = new LinkedHashMap<>();
        o.put("ثواني", seconds);
        o.put("مرحلة", done ? "انتهى" : breathingPhaseAt(seconds,
                m.get("inhale"), m.get("hold"), m.get("exhale")));
        o.put("دورة", Math.min((long) num(m.get("cycles")),
                seconds / Math.max(1, cycleLen) + 1));
        o.put("دورات", m.get("cycles"));
        o.put("شغال", Boolean.TRUE.equals(m.get("running")) && !done);
        o.put("نسبة", goalPercent(seconds, breathingTotal(m)));
        return o;
    }
    private static Object breathingFire(Map<String, Object> m) {
        m.put("percent", goalPercent(m.get("seconds"),
                breathingTotal(m)));
        redraw(m);
        fire(m, breathingOut(m));
        return breathingOut(m);
    }
    public static Object calmBreathingTimer(ViewGroup parent,
                                            Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 0, 4, "مؤقت_تنفس_هادي");
        long inhale = a.length > 0 ? (long) num(a[0]) : 4;
        long hold = a.length > 1 ? (long) num(a[1]) : 4;
        long exhale = a.length > 2 ? (long) num(a[2]) : 6;
        long cycles = a.length > 3 ? (long) num(a[3]) : 6;
        if (inhale < 1 || inhale > 30 || hold < 0 || hold > 30
                || exhale < 1 || exhale > 30)
            throw new RuntimeException(
                    "مؤقت_تنفس_هادي الشهيق/الزفير 1..30 والحبس 0..30");
        if (cycles < 1 || cycles > 60) throw new RuntimeException(
                "مؤقت_تنفس_هادي الدورات من 1 لـ60");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("inhale", inhale);
        m.put("hold", hold);
        m.put("exhale", exhale);
        m.put("cycles", cycles);
        m.put("seconds", 0L);
        m.put("running", false);
        m.put("percent", 0L);
        LinearLayout box = shell(parent, "مؤقت_تنفس_هادي",
                "schedule", "تنفس هادي", m, cb[0]);
        final Map<String, Object> st = stOf(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            BreathView view = new BreathView(body.getContext(), st);
            view.setOnClickListener(v -> advanceBreathingState(st, 1));
            body.addView(view, SahlUI.lp(body, 4));
            Map<String, Object> o = breathingOut(st);
            addText(body, text(o.get("مرحلة")) + " — دورة "
                    + text(o.get("دورة")) + " من "
                    + text(o.get("دورات")) + "  ("
                    + text(o.get("نسبة")) + "%)",
                    13.5f, SahlUI.TEXT_DIM, false);
            LinearLayout r = pillRow(body);
            addPill(r, "تقدم ثانية", true,
                    () -> advanceBreathingState(st, 1));
            addPill(r, "دورة كاملة", false, () ->
                    advanceBreathingState(st, (long) (num(st.get("inhale"))
                            + num(st.get("hold"))
                            + num(st.get("exhale")))));
            addPill(r, "صفر", false, () -> {
                st.put("seconds", 0L);
                st.put("running", false);
                breathingFire(st);
            });
        });
        redraw(st);
        return box;
    }
    private static Object advanceBreathingState(
            Map<String, Object> m, Object stepValue) {
        long step = (long) num(stepValue);
        if (step <= 0) throw new RuntimeException(
                "تقدم_تنفس الثواني لازم موجبة");
        long next = Math.min(breathingTotal(m),
                (long) num(m.get("seconds")) + step);
        if (next != (long) num(m.get("seconds"))) {
            m.put("seconds", next);
            if (next >= breathingTotal(m)) m.put("running", false);
            return breathingFire(m);
        }
        return breathingOut(m);
    }
    public static Object breathingValue(Object view) {
        return breathingOut(handle(view, "مؤقت_تنفس_هادي",
                "قيمة_تنفس"));
    }
    public static Object advanceBreathing(Object view) {
        return advanceBreathing(view, 1);
    }
    public static Object advanceBreathing(Object view, Object step) {
        return advanceBreathingState(handle(view, "مؤقت_تنفس_هادي",
                "تقدم_تنفس"), step);
    }
    public static Object startBreathing(Object view) {
        Map<String, Object> m = handle(view, "مؤقت_تنفس_هادي",
                "ابدا_تنفس");
        if (num(m.get("seconds")) >= breathingTotal(m))
            m.put("seconds", 0L);
        if (!Boolean.TRUE.equals(m.get("running"))) {
            m.put("running", true);
            return breathingFire(m);
        }
        return breathingOut(m);
    }
    public static Object pauseBreathing(Object view) {
        Map<String, Object> m = handle(view, "مؤقت_تنفس_هادي",
                "اوقف_تنفس");
        if (Boolean.TRUE.equals(m.get("running"))) {
            m.put("running", false);
            return breathingFire(m);
        }
        return breathingOut(m);
    }
    public static Object resetBreathing(Object view) {
        Map<String, Object> m = handle(view, "مؤقت_تنفس_هادي",
                "صفر_تنفس");
        if (num(m.get("seconds")) != 0
                || Boolean.TRUE.equals(m.get("running"))) {
            m.put("seconds", 0L);
            m.put("running", false);
            return breathingFire(m);
        }
        return breathingOut(m);
    }
    public static Object currentBreathingPhase(Object view) {
        return breathingOut(handle(view, "مؤقت_تنفس_هادي",
                "مرحلة_تنفس_حالية")).get("مرحلة");
    }

    // ---------------- صحة: سجل مزاج ----------------
    @SuppressWarnings("unchecked")
    private static List<Object> moodOut(Map<String, Object> m) {
        return copyList(m.get("days"));
    }
    public static Object dailyMoodLog(ViewGroup parent,
                                      Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "سجل_مزاج_يومي");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("days", validateMoodDays(a[0]));
        LinearLayout box = shell(parent, "سجل_مزاج_يومي",
                "favorite", "مزاج الأسبوع", m, cb[0]);
        final Map<String, Object> st = stOf(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            body.addView(new MoodView(body.getContext(), st),
                    SahlUI.lp(body, 4));
            addText(body, "المتوسط " + text(moodAverageState(st))
                    + " — " + text(moodLabel(moodAverageState(st)))
                    + "، أفضل يوم " + text(bestMoodDayState(st)),
                    13.5f, SahlUI.TEXT_DIM, false);
            LinearLayout r = pillRow(body);
            List<Map<String, Object>> days =
                    (List<Map<String, Object>>) st.get("days");
            for (int i = 0; i < days.size(); i++) {
                final int idx = i;
                addPill(r, text(days.get(i).get("عنوان")) + " "
                        + text(days.get(i).get("مزاج")), false, () -> {
                    long next = (long) num(
                            days.get(idx).get("مزاج")) % 5 + 1;
                    setDayMoodState(st, idx, next);
                });
            }
        });
        redraw(st);
        return box;
    }
    @SuppressWarnings("unchecked")
    private static Object moodAverageState(Map<String, Object> m) {
        List<Map<String, Object>> days =
                (List<Map<String, Object>>) m.get("days");
        double sum = 0;
        for (Map<String, Object> d : days) sum += num(d.get("مزاج"));
        return round1(sum / days.size());
    }
    @SuppressWarnings("unchecked")
    private static Object bestMoodDayState(Map<String, Object> m) {
        List<Map<String, Object>> days =
                (List<Map<String, Object>>) m.get("days");
        Map<String, Object> best = days.get(0);
        for (Map<String, Object> d : days)
            if (num(d.get("مزاج")) > num(best.get("مزاج"))) best = d;
        return best.get("عنوان");
    }
    @SuppressWarnings("unchecked")
    private static Object setDayMoodState(Map<String, Object> m,
                                          Object day, Object score) {
        List<Map<String, Object>> days =
                (List<Map<String, Object>>) m.get("days");
        int idx = indexOf(titlesOf(days, "عنوان"), day, "يوم مزاج");
        long s = (long) num(score);
        if (s < 1 || s > 5) throw new RuntimeException(
                "عين_مزاج_يوم الدرجة من 1 لـ5");
        if ((long) num(days.get(idx).get("مزاج")) != s) {
            days.get(idx).put("مزاج", s);
            redraw(m);
            fire(m, moodOut(m));
        }
        return moodOut(m);
    }
    public static Object moodValue(Object view) {
        return moodOut(handle(view, "سجل_مزاج_يومي", "قيمة_مزاج"));
    }
    public static Object setDayMood(Object view, Object day,
                                    Object score) {
        return setDayMoodState(handle(view, "سجل_مزاج_يومي",
                "عين_مزاج_يوم"), day, score);
    }
    public static Object moodAverage(Object view) {
        return moodAverageState(handle(view, "سجل_مزاج_يومي",
                "متوسط_مزاج"));
    }
    public static Object bestMoodDay(Object view) {
        return bestMoodDayState(handle(view, "سجل_مزاج_يومي",
                "افضل_يوم_مزاج"));
    }
    public static Object updateMoodLog(Object view, Object value) {
        Map<String, Object> m = handle(view, "سجل_مزاج_يومي",
                "حدث_مزاج");
        m.put("days", validateMoodDays(value));
        redraw(m);
        fire(m, moodOut(m));
        return moodOut(m);
    }

    // ---------------- مال: ميزانية ----------------
    @SuppressWarnings("unchecked")
    private static List<Object> budgetOut(Map<String, Object> m) {
        return copyList(m.get("items"));
    }
    @SuppressWarnings("unchecked")
    private static double[] budgetTotals(Map<String, Object> m) {
        double limit = 0, spent = 0;
        for (Map<String, Object> i
                : (List<Map<String, Object>>) m.get("items")) {
            limit += num(i.get("حد"));
            spent += num(i.get("مصروف"));
        }
        return new double[]{limit, spent};
    }
    public static Object monthlyBudgetPlanner(ViewGroup parent,
                                              Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "مخطط_ميزانية_شهرية");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("items", validateBudgetItems(a[0]));
        LinearLayout box = shell(parent, "مخطط_ميزانية_شهرية",
                "calculate", "ميزانية الشهر", m, cb[0]);
        final Map<String, Object> st = stOf(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            double[] t = budgetTotals(st);
            st.put("percent", goalPercent(t[1], t[0]));
            addBar(body, st, "ميزانية الشهر");
            addText(body, "مصروف " + text(norm(t[1])) + " من "
                    + text(norm(t[0])) + "  ("
                    + text(goalPercent(t[1], t[0])) + "%)",
                    14f, SahlUI.TEXT, true);
            List<Map<String, Object>> items =
                    (List<Map<String, Object>>) st.get("items");
            for (int i = 0; i < items.size(); i++) {
                final int idx = i;
                Map<String, Object> item = items.get(i);
                boolean over = num(item.get("مصروف"))
                        > num(item.get("حد"));
                addRow(body, over ? "notifications" : "check_circle",
                        text(item.get("عنوان")),
                        text(item.get("مصروف")) + " / "
                                + text(item.get("حد")),
                        over ? 0xFFB3261E : PALETTE[i % PALETTE.length],
                        () -> spendBudgetState(st, idx, 50));
            }
            addText(body, "اضغط بنداً لإضافة مصروف 50",
                    12.5f, SahlUI.TEXT_DIM, false);
        });
        redraw(st);
        return box;
    }
    @SuppressWarnings("unchecked")
    private static Object spendBudgetState(Map<String, Object> m,
                                           Object item, Object amount) {
        if (num(amount) < 0) throw new RuntimeException(
                "اصرف_ميزانية المبلغ ماينفعش سالب");
        List<Map<String, Object>> items =
                (List<Map<String, Object>>) m.get("items");
        int idx = indexOf(titlesOf(items, "عنوان"), item,
                "بند ميزانية");
        items.get(idx).put("مصروف", norm(
                num(items.get(idx).get("مصروف")) + num(amount)));
        redraw(m);
        fire(m, budgetOut(m));
        return budgetOut(m);
    }
    public static Object budgetValue(Object view) {
        return budgetOut(handle(view, "مخطط_ميزانية_شهرية",
                "قيمة_ميزانية"));
    }
    public static Object spendBudget(Object view, Object item,
                                     Object amount) {
        return spendBudgetState(handle(view, "مخطط_ميزانية_شهرية",
                "اصرف_ميزانية"), item, amount);
    }
    @SuppressWarnings("unchecked")
    public static Object setBudgetLimit(Object view, Object item,
                                        Object limit) {
        Map<String, Object> m = handle(view, "مخطط_ميزانية_شهرية",
                "عين_حد_ميزانية");
        if (num(limit) <= 0) throw new RuntimeException(
                "عين_حد_ميزانية الحد لازم موجب");
        List<Map<String, Object>> items =
                (List<Map<String, Object>>) m.get("items");
        int idx = indexOf(titlesOf(items, "عنوان"), item,
                "بند ميزانية");
        if (!norm(num(limit)).equals(items.get(idx).get("حد"))) {
            items.get(idx).put("حد", norm(num(limit)));
            redraw(m);
            fire(m, budgetOut(m));
        }
        return budgetOut(m);
    }
    public static Object budgetTotal(Object view) {
        Map<String, Object> m = handle(view, "مخطط_ميزانية_شهرية",
                "مجموع_ميزانية");
        double[] t = budgetTotals(m);
        Map<String, Object> o = new LinkedHashMap<>();
        o.put("حد", norm(t[0]));
        o.put("مصروف", norm(t[1]));
        o.put("نسبة", goalPercent(t[1], t[0]));
        return o;
    }
    public static Object budgetRemaining(Object view) {
        double[] t = budgetTotals(handle(view,
                "مخطط_ميزانية_شهرية", "باقي_ميزانية"));
        return norm(t[0] - t[1]);
    }
    @SuppressWarnings("unchecked")
    public static Object budgetOverItems(Object view) {
        Map<String, Object> m = handle(view, "مخطط_ميزانية_شهرية",
                "بنود_تجاوزت_ميزانية");
        List<Object> out = new ArrayList<>();
        for (Map<String, Object> i
                : (List<Map<String, Object>>) m.get("items"))
            if (num(i.get("مصروف")) > num(i.get("حد")))
                out.add(i.get("عنوان"));
        return out;
    }

    // ---------------- مال: ادخار ----------------
    private static Map<String, Object> savingsOut(
            Map<String, Object> m) {
        Map<String, Object> o = new LinkedHashMap<>();
        o.put("عنوان", m.get("title"));
        o.put("هدف", m.get("goal"));
        o.put("حالي", m.get("current"));
        o.put("نسبة", goalPercent(m.get("current"), m.get("goal")));
        o.put("باقي", norm(Math.max(0,
                num(m.get("goal")) - num(m.get("current")))));
        return o;
    }
    private static Object savingsSetState(Map<String, Object> m,
                                          Object value) {
        Object next = clamp(value, 0, num(m.get("goal")) * 10);
        if (!next.equals(m.get("current"))) {
            m.put("current", next);
            redraw(m);
            fire(m, savingsOut(m));
        }
        return savingsOut(m);
    }
    public static Object savingsGoalTracker(ViewGroup parent,
                                            Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 2, 3, "متتبع_ادخار_هدف");
        if (num(a[1]) <= 0) throw new RuntimeException(
                "متتبع_ادخار_هدف الهدف لازم موجب");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("title", text(a[0]));
        m.put("goal", norm(num(a[1])));
        m.put("current", a.length > 2
                ? clamp(a[2], 0, num(a[1]) * 10) : 0L);
        LinearLayout box = shell(parent, "متتبع_ادخار_هدف",
                "save", text(a[0]), m, cb[0]);
        final Map<String, Object> st = stOf(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            addBar(body, st, "ادخار الهدف");
            addText(body, text(st.get("current")) + " من "
                    + text(st.get("goal")) + "  ("
                    + text(goalPercent(st.get("current"),
                            st.get("goal"))) + "%)",
                    14f, SahlUI.TEXT, true);
            LinearLayout r = pillRow(body);
            addPill(r, "إيداع 100", true, () -> savingsSetState(st,
                    num(st.get("current")) + 100));
            addPill(r, "إيداع 500", false, () -> savingsSetState(st,
                    num(st.get("current")) + 500));
        });
        redraw(st);
        return box;
    }
    public static Object savingsValue(Object view) {
        return savingsOut(handle(view, "متتبع_ادخار_هدف",
                "قيمة_ادخار"));
    }
    public static Object depositSavings(Object view, Object amount) {
        Map<String, Object> m = handle(view, "متتبع_ادخار_هدف",
                "اودع_ادخار");
        if (num(amount) <= 0) throw new RuntimeException(
                "اودع_ادخار المبلغ لازم موجب");
        return savingsSetState(m, num(m.get("current")) + num(amount));
    }
    public static Object withdrawSavings(Object view, Object amount) {
        Map<String, Object> m = handle(view, "متتبع_ادخار_هدف",
                "اسحب_ادخار");
        if (num(amount) <= 0) throw new RuntimeException(
                "اسحب_ادخار المبلغ لازم موجب");
        if (num(amount) > num(m.get("current")))
            throw new RuntimeException(
                    "اسحب_ادخار المبلغ أكبر من المدخر الحالي");
        return savingsSetState(m, num(m.get("current")) - num(amount));
    }
    public static Object savingsPercent(Object view) {
        Map<String, Object> m = handle(view, "متتبع_ادخار_هدف",
                "نسبة_ادخار");
        return goalPercent(m.get("current"), m.get("goal"));
    }
    public static Object savingsRemaining(Object view) {
        return savingsOut(handle(view, "متتبع_ادخار_هدف",
                "باقي_ادخار")).get("باقي");
    }
    public static Object isSavingsComplete(Object view) {
        Map<String, Object> m = handle(view, "متتبع_ادخار_هدف",
                "هل_اكتمل_ادخار");
        return num(m.get("current")) >= num(m.get("goal"));
    }

    // ---------------- مال: فواتير ----------------
    @SuppressWarnings("unchecked")
    private static List<Object> billsOut(Map<String, Object> m) {
        return copyList(m.get("bills"));
    }
    @SuppressWarnings("unchecked")
    private static double billsSum(Map<String, Object> m,
                                   Boolean paid) {
        double sum = 0;
        for (Map<String, Object> b
                : (List<Map<String, Object>>) m.get("bills"))
            if (paid == null
                    || paid.equals(b.get("مدفوعة")))
                sum += num(b.get("مبلغ"));
        return sum;
    }
    public static Object monthlyBillsList(ViewGroup parent,
                                          Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "قائمة_فواتير_شهرية");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("bills", validateBills(a[0]));
        LinearLayout box = shell(parent, "قائمة_فواتير_شهرية",
                "notifications", "فواتير الشهر", m, cb[0]);
        final Map<String, Object> st = stOf(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            addText(body, "باقي " + text(norm(billsSum(st, false)))
                    + " من " + text(norm(billsSum(st, null))),
                    14f, SahlUI.TEXT, true);
            List<Map<String, Object>> bills =
                    (List<Map<String, Object>>) st.get("bills");
            for (int i = 0; i < bills.size(); i++) {
                final int idx = i;
                Map<String, Object> b = bills.get(i);
                boolean paid = Boolean.TRUE.equals(b.get("مدفوعة"));
                addRow(body, paid ? "check_circle" : "schedule",
                        text(b.get("عنوان")) + " — يوم "
                                + text(b.get("يوم")),
                        text(b.get("مبلغ")),
                        paid ? PALETTE[0] : PALETTE[2],
                        () -> toggleBillState(st, idx));
            }
        });
        redraw(st);
        return box;
    }
    @SuppressWarnings("unchecked")
    private static Object toggleBillState(Map<String, Object> m,
                                          Object bill) {
        List<Map<String, Object>> bills =
                (List<Map<String, Object>>) m.get("bills");
        int idx = indexOf(titlesOf(bills, "عنوان"), bill, "فاتورة");
        bills.get(idx).put("مدفوعة",
                !Boolean.TRUE.equals(bills.get(idx).get("مدفوعة")));
        redraw(m);
        fire(m, billsOut(m));
        return billsOut(m);
    }
    public static Object billsValue(Object view) {
        return billsOut(handle(view, "قائمة_فواتير_شهرية",
                "قيمة_فواتير"));
    }
    public static Object toggleBillPaid(Object view, Object bill) {
        return toggleBillState(handle(view, "قائمة_فواتير_شهرية",
                "بدل_دفع_فاتورة"), bill);
    }
    @SuppressWarnings("unchecked")
    public static Object setBillPaid(Object view, Object bill,
                                     Object paid) {
        Map<String, Object> m = handle(view, "قائمة_فواتير_شهرية",
                "عين_دفع_فاتورة");
        List<Map<String, Object>> bills =
                (List<Map<String, Object>>) m.get("bills");
        int idx = indexOf(titlesOf(bills, "عنوان"), bill, "فاتورة");
        boolean next = Boolean.TRUE.equals(paid);
        if (!Boolean.valueOf(next).equals(bills.get(idx).get("مدفوعة"))) {
            bills.get(idx).put("مدفوعة", next);
            redraw(m);
            fire(m, billsOut(m));
        }
        return billsOut(m);
    }
    public static Object billsTotal(Object view) {
        return norm(billsSum(handle(view, "قائمة_فواتير_شهرية",
                "مجموع_فواتير"), null));
    }
    public static Object billsPaidTotal(Object view) {
        return norm(billsSum(handle(view, "قائمة_فواتير_شهرية",
                "مدفوع_فواتير"), true));
    }
    public static Object billsRemaining(Object view) {
        return norm(billsSum(handle(view, "قائمة_فواتير_شهرية",
                "باقي_فواتير"), false));
    }
    @SuppressWarnings("unchecked")
    public static Object unpaidBills(Object view) {
        Map<String, Object> m = handle(view, "قائمة_فواتير_شهرية",
                "فواتير_غير_مدفوعة");
        List<Object> out = new ArrayList<>();
        for (Map<String, Object> b
                : (List<Map<String, Object>>) m.get("bills"))
            if (!Boolean.TRUE.equals(b.get("مدفوعة")))
                out.add(b.get("عنوان"));
        return out;
    }

    // ---------------- مال: محول عملات ----------------
    private static Map<String, Object> currencyOut(
            Map<String, Object> m) {
        Map<String, Object> o = new LinkedHashMap<>();
        o.put("مبلغ", m.get("amount"));
        o.put("عملات", copyList(m.get("currencies")));
        return o;
    }
    @SuppressWarnings("unchecked")
    private static Map<String, Object> currencyRow(
            Map<String, Object> m, Object code) {
        List<Map<String, Object>> list =
                (List<Map<String, Object>>) m.get("currencies");
        return list.get(indexOf(titlesOf(list, "رمز"), code, "عملة"));
    }
    public static Object quickCurrencyConverter(ViewGroup parent,
                                                Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "محول_عملات_سريع");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("currencies", validateCurrencies(a[0]));
        m.put("amount", a.length > 1 ? clamp(a[1], 0, 1e12) : 100L);
        LinearLayout box = shell(parent, "محول_عملات_سريع",
                "language", "محول عملات", m, cb[0]);
        final Map<String, Object> st = stOf(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            List<Map<String, Object>> list =
                    (List<Map<String, Object>>) st.get("currencies");
            String base = text(list.get(0).get("رمز"));
            addText(body, text(st.get("amount")) + " " + base
                    + " تساوي:", 14f, SahlUI.TEXT, true);
            for (int i = 1; i < list.size(); i++) {
                Map<String, Object> c = list.get(i);
                addRow(body, "language", text(c.get("رمز")),
                        text(currencyConvertRate(st.get("amount"),
                                list.get(0).get("سعر"), c.get("سعر"))),
                        PALETTE[i % PALETTE.length], null);
            }
            LinearLayout r = pillRow(body);
            addPill(r, "+100", true, () -> setCurrencyAmountState(
                    st, num(st.get("amount")) + 100));
            addPill(r, "100", false,
                    () -> setCurrencyAmountState(st, 100));
            addPill(r, "1000", false,
                    () -> setCurrencyAmountState(st, 1000));
        });
        redraw(st);
        return box;
    }
    private static Object setCurrencyAmountState(
            Map<String, Object> m, Object amount) {
        if (num(amount) < 0) throw new RuntimeException(
                "عين_مبلغ_عملات المبلغ ماينفعش سالب");
        Object next = clamp(amount, 0, 1e12);
        if (!next.equals(m.get("amount"))) {
            m.put("amount", next);
            redraw(m);
            fire(m, currencyOut(m));
        }
        return currencyOut(m);
    }
    public static Object currencyConverterValue(Object view) {
        return currencyOut(handle(view, "محول_عملات_سريع",
                "قيمة_محول_عملات"));
    }
    public static Object setCurrencyAmount(Object view,
                                           Object amount) {
        return setCurrencyAmountState(handle(view,
                "محول_عملات_سريع", "عين_مبلغ_عملات"), amount);
    }
    public static Object convertCurrency(Object view, Object from,
                                         Object to) {
        Map<String, Object> m = handle(view, "محول_عملات_سريع",
                "حول_عملة");
        return convertCurrency(view, from, to, m.get("amount"));
    }
    public static Object convertCurrency(Object view, Object from,
                                         Object to, Object amount) {
        Map<String, Object> m = handle(view, "محول_عملات_سريع",
                "حول_عملة");
        if (num(amount) < 0) throw new RuntimeException(
                "حول_عملة المبلغ ماينفعش سالب");
        return currencyConvertRate(amount,
                currencyRow(m, from).get("سعر"),
                currencyRow(m, to).get("سعر"));
    }
    public static Object setCurrencyRate(Object view, Object code,
                                         Object rate) {
        Map<String, Object> m = handle(view, "محول_عملات_سريع",
                "عين_سعر_عملة");
        if (num(rate) <= 0) throw new RuntimeException(
                "عين_سعر_عملة السعر لازم موجب");
        Map<String, Object> row = currencyRow(m, code);
        if (!norm(num(rate)).equals(row.get("سعر"))) {
            row.put("سعر", norm(num(rate)));
            redraw(m);
            fire(m, currencyOut(m));
        }
        return currencyOut(m);
    }

    // ---------------- دراسة: بطاقات مراجعة ----------------
    @SuppressWarnings("unchecked")
    private static Map<String, Object> flashcardsOut(
            Map<String, Object> m) {
        List<Map<String, Object>> cards =
                (List<Map<String, Object>>) m.get("cards");
        int current = (int) num(m.get("current"));
        Map<String, Object> card = cards.get(current);
        long known = 0;
        for (Map<String, Object> c : cards)
            if (Boolean.TRUE.equals(c.get("معروفة"))) known++;
        Map<String, Object> o = new LinkedHashMap<>();
        o.put("رقم", (long) current);
        o.put("عدد", (long) cards.size());
        o.put("سؤال", card.get("سؤال"));
        o.put("جواب", Boolean.TRUE.equals(m.get("flipped"))
                ? card.get("جواب") : "");
        o.put("مقلوبة", m.get("flipped"));
        o.put("معروفة", known);
        return o;
    }
    private static Object flashcardsFire(Map<String, Object> m) {
        redraw(m);
        fire(m, flashcardsOut(m));
        return flashcardsOut(m);
    }
    public static Object studyFlashcards(ViewGroup parent,
                                         Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "بطاقات_مراجعة_دراسية");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("cards", validateFlashcards(a[0]));
        m.put("current", 0L);
        m.put("flipped", false);
        LinearLayout box = shell(parent, "بطاقات_مراجعة_دراسية",
                "auto_awesome", "بطاقات مراجعة", m, cb[0]);
        final Map<String, Object> st = stOf(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            Map<String, Object> o = flashcardsOut(st);
            addText(body, "بطاقة " + (num(o.get("رقم")) + 1)
                    + " من " + text(o.get("عدد")) + " — معروفة "
                    + text(o.get("معروفة")), 12.5f,
                    SahlUI.TEXT_DIM, false);
            addText(body, text(o.get("سؤال")), 17f,
                    SahlUI.TEXT, true);
            if (Boolean.TRUE.equals(o.get("مقلوبة")))
                addText(body, text(o.get("جواب")), 15f,
                        SahlUI.ACCENT, true);
            else addText(body, "اضغط اقلب عشان تشوف الجواب",
                    13f, SahlUI.TEXT_DIM, false);
            LinearLayout r = pillRow(body);
            addPill(r, "اقلب", true, () -> flipFlashcardState(st));
            addPill(r, "عارفها", false,
                    () -> markFlashcardState(st, true));
            addPill(r, "لسه", false,
                    () -> markFlashcardState(st, false));
            addPill(r, "التالي", false,
                    () -> moveFlashcardState(st, 1));
            addPill(r, "السابق", false,
                    () -> moveFlashcardState(st, -1));
        });
        redraw(st);
        return box;
    }
    private static Object flipFlashcardState(Map<String, Object> m) {
        m.put("flipped", !Boolean.TRUE.equals(m.get("flipped")));
        return flashcardsFire(m);
    }
    @SuppressWarnings("unchecked")
    private static Object moveFlashcardState(Map<String, Object> m,
                                             int delta) {
        List<Map<String, Object>> cards =
                (List<Map<String, Object>>) m.get("cards");
        int next = (int) ((num(m.get("current")) + delta)
                % cards.size());
        if (next < 0) next += cards.size();
        if (next != (int) num(m.get("current"))
                || Boolean.TRUE.equals(m.get("flipped"))) {
            m.put("current", (long) next);
            m.put("flipped", false);
            return flashcardsFire(m);
        }
        return flashcardsOut(m);
    }
    @SuppressWarnings("unchecked")
    private static Object markFlashcardState(Map<String, Object> m,
                                             Object known) {
        List<Map<String, Object>> cards =
                (List<Map<String, Object>>) m.get("cards");
        Map<String, Object> card =
                cards.get((int) num(m.get("current")));
        boolean next = Boolean.TRUE.equals(known);
        if (!Boolean.valueOf(next).equals(card.get("معروفة"))) {
            card.put("معروفة", next);
            return flashcardsFire(m);
        }
        return flashcardsOut(m);
    }
    public static Object flashcardsValue(Object view) {
        return flashcardsOut(handle(view, "بطاقات_مراجعة_دراسية",
                "قيمة_بطاقات_مراجعة"));
    }
    public static Object flipFlashcard(Object view) {
        return flipFlashcardState(handle(view,
                "بطاقات_مراجعة_دراسية", "اقلب_بطاقة_مراجعة"));
    }
    public static Object nextFlashcard(Object view) {
        return moveFlashcardState(handle(view,
                "بطاقات_مراجعة_دراسية", "بطاقة_مراجعة_تالية"), 1);
    }
    public static Object previousFlashcard(Object view) {
        return moveFlashcardState(handle(view,
                "بطاقات_مراجعة_دراسية", "بطاقة_مراجعة_سابقة"), -1);
    }
    public static Object markFlashcard(Object view, Object known) {
        return markFlashcardState(handle(view,
                "بطاقات_مراجعة_دراسية", "علم_بطاقة_مراجعة"), known);
    }
    @SuppressWarnings("unchecked")
    public static Object flashcardsProgress(Object view) {
        Map<String, Object> m = handle(view, "بطاقات_مراجعة_دراسية",
                "تقدم_بطاقات_مراجعة");
        List<Map<String, Object>> cards =
                (List<Map<String, Object>>) m.get("cards");
        long known = 0;
        for (Map<String, Object> c : cards)
            if (Boolean.TRUE.equals(c.get("معروفة"))) known++;
        return goalPercent(known, cards.size());
    }

    // ---------------- دراسة: جلسة تركيز ----------------
    private static long focusPhaseLen(Map<String, Object> m) {
        return (long) num("تركيز".equals(text(m.get("phase")))
                ? m.get("focus") : m.get("rest"));
    }
    private static Map<String, Object> focusOut(
            Map<String, Object> m) {
        Map<String, Object> o = new LinkedHashMap<>();
        o.put("مرحلة", m.get("phase"));
        o.put("دورة", m.get("cycle"));
        o.put("دورات", m.get("cycles"));
        o.put("دقائق_مرحلة", m.get("elapsed"));
        o.put("طول_مرحلة", focusPhaseLen(m));
        o.put("تركيز_منجز", m.get("doneFocus"));
        o.put("نسبة", goalPercent(m.get("doneFocus"),
                num(m.get("focus")) * num(m.get("cycles"))));
        return o;
    }
    private static Object focusFire(Map<String, Object> m) {
        m.put("percent", goalPercent(m.get("doneFocus"),
                num(m.get("focus")) * num(m.get("cycles"))));
        redraw(m);
        fire(m, focusOut(m));
        return focusOut(m);
    }
    private static Object completeFocusState(Map<String, Object> m) {
        String phase = text(m.get("phase"));
        if ("انتهت".equals(phase)) return focusOut(m);
        if ("تركيز".equals(phase)) {
            long done = (long) Math.min(
                    num(m.get("focus")) * num(m.get("cycles")),
                    num(m.get("doneFocus")) + num(m.get("focus"))
                            - num(m.get("elapsed")));
            m.put("doneFocus", done);
            if (num(m.get("cycle")) >= num(m.get("cycles"))) {
                m.put("phase", "انتهت");
                m.put("elapsed", 0L);
            } else if (num(m.get("rest")) > 0) {
                m.put("phase", "راحة");
                m.put("elapsed", 0L);
            } else {
                m.put("cycle", (long) num(m.get("cycle")) + 1);
                m.put("elapsed", 0L);
            }
        } else {
            m.put("cycle", (long) num(m.get("cycle")) + 1);
            m.put("phase", "تركيز");
            m.put("elapsed", 0L);
        }
        return focusFire(m);
    }
    public static Object studyFocusSession(ViewGroup parent,
                                           Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 0, 3, "جلسة_تركيز_دراسية");
        long focus = a.length > 0 ? (long) num(a[0]) : 25;
        long rest = a.length > 1 ? (long) num(a[1]) : 5;
        long cycles = a.length > 2 ? (long) num(a[2]) : 4;
        if (focus < 1 || focus > 180 || rest < 0 || rest > 60
                || cycles < 1 || cycles > 12)
            throw new RuntimeException(
                    "جلسة_تركيز_دراسية تركيز 1..180 وراحة 0..60 "
                            + "ودورات 1..12");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("focus", focus);
        m.put("rest", rest);
        m.put("cycles", cycles);
        m.put("phase", "تركيز");
        m.put("cycle", 1L);
        m.put("elapsed", 0L);
        m.put("doneFocus", 0L);
        m.put("percent", 0L);
        LinearLayout box = shell(parent, "جلسة_تركيز_دراسية",
                "schedule", "جلسة تركيز", m, cb[0]);
        final Map<String, Object> st = stOf(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            addBar(body, st, "جلسة تركيز");
            Map<String, Object> o = focusOut(st);
            addText(body, text(o.get("مرحلة")) + " — دورة "
                    + text(o.get("دورة")) + " من "
                    + text(o.get("دورات")) + "، "
                    + text(o.get("دقائق_مرحلة")) + " / "
                    + text(o.get("طول_مرحلة")) + " دقيقة",
                    14f, SahlUI.TEXT, true);
            LinearLayout r = pillRow(body);
            addPill(r, "+5 دقائق", true,
                    () -> advanceFocusState(st, 5));
            addPill(r, "اكمل المرحلة", false,
                    () -> completeFocusState(st));
            addPill(r, "صفر", false, () -> resetFocusState(st));
        });
        redraw(st);
        return box;
    }
    private static Object advanceFocusState(Map<String, Object> m,
                                            Object stepValue) {
        long step = (long) num(stepValue);
        if (step <= 0) throw new RuntimeException(
                "تقدم_جلسة_تركيز الدقائق لازم موجبة");
        if ("انتهت".equals(text(m.get("phase")))) return focusOut(m);
        long remaining = focusPhaseLen(m) - (long) num(m.get("elapsed"));
        if (step >= remaining) return completeFocusState(m);
        m.put("elapsed", (long) num(m.get("elapsed")) + step);
        if ("تركيز".equals(text(m.get("phase"))))
            m.put("doneFocus", (long) num(m.get("doneFocus")) + step);
        return focusFire(m);
    }
    private static Object resetFocusState(Map<String, Object> m) {
        m.put("phase", "تركيز");
        m.put("cycle", 1L);
        m.put("elapsed", 0L);
        m.put("doneFocus", 0L);
        return focusFire(m);
    }
    public static Object focusSessionValue(Object view) {
        return focusOut(handle(view, "جلسة_تركيز_دراسية",
                "قيمة_جلسة_تركيز"));
    }
    public static Object advanceFocusSession(Object view) {
        return advanceFocusSession(view, 1);
    }
    public static Object advanceFocusSession(Object view,
                                             Object step) {
        return advanceFocusState(handle(view, "جلسة_تركيز_دراسية",
                "تقدم_جلسة_تركيز"), step);
    }
    public static Object completeFocusPhase(Object view) {
        return completeFocusState(handle(view, "جلسة_تركيز_دراسية",
                "اكمل_مرحلة_تركيز"));
    }
    public static Object resetFocusSession(Object view) {
        return resetFocusState(handle(view, "جلسة_تركيز_دراسية",
                "صفر_جلسة_تركيز"));
    }
    public static Object focusSessionPhase(Object view) {
        return handle(view, "جلسة_تركيز_دراسية",
                "مرحلة_جلسة_تركيز").get("phase");
    }

    // ---------------- دراسة: خطة مذاكرة ----------------
    @SuppressWarnings("unchecked")
    private static List<Object> studyOut(Map<String, Object> m) {
        return copyList(m.get("subjects"));
    }
    public static Object weeklyStudyPlan(ViewGroup parent,
                                         Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "خطة_مذاكرة_أسبوعية");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("subjects", validateStudyPlan(a[0]));
        LinearLayout box = shell(parent, "خطة_مذاكرة_أسبوعية",
                "edit", "خطة مذاكرة الأسبوع", m, cb[0]);
        final Map<String, Object> st = stOf(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            st.put("percent", studyProgressState(st));
            addBar(body, st, "خطة مذاكرة");
            addText(body, "التقدم الكلي "
                    + text(studyProgressState(st)) + "% — الأضعف: "
                    + text(weakestSubjectState(st)),
                    13.5f, SahlUI.TEXT_DIM, false);
            List<Map<String, Object>> subjects =
                    (List<Map<String, Object>>) st.get("subjects");
            for (int i = 0; i < subjects.size(); i++) {
                final int idx = i;
                Map<String, Object> s = subjects.get(i);
                addRow(body, "edit", text(s.get("عنوان")),
                        text(s.get("منجز")) + " / "
                                + text(s.get("هدف")) + " د",
                        PALETTE[i % PALETTE.length],
                        () -> logStudyState(st, idx, 30));
            }
            addText(body, "اضغط مادة لتسجيل 30 دقيقة",
                    12.5f, SahlUI.TEXT_DIM, false);
        });
        redraw(st);
        return box;
    }
    @SuppressWarnings("unchecked")
    private static Object studyProgressState(Map<String, Object> m) {
        double goal = 0, done = 0;
        for (Map<String, Object> s
                : (List<Map<String, Object>>) m.get("subjects")) {
            goal += num(s.get("هدف"));
            done += Math.min(num(s.get("منجز")), num(s.get("هدف")));
        }
        return goalPercent(done, goal);
    }
    @SuppressWarnings("unchecked")
    private static Object weakestSubjectState(
            Map<String, Object> m) {
        List<Map<String, Object>> subjects =
                (List<Map<String, Object>>) m.get("subjects");
        Map<String, Object> weakest = subjects.get(0);
        for (Map<String, Object> s : subjects)
            if (num(s.get("منجز")) / num(s.get("هدف"))
                    < num(weakest.get("منجز"))
                            / num(weakest.get("هدف")))
                weakest = s;
        return weakest.get("عنوان");
    }
    @SuppressWarnings("unchecked")
    private static Object logStudyState(Map<String, Object> m,
                                        Object subject,
                                        Object minutes) {
        if (num(minutes) <= 0) throw new RuntimeException(
                "سجل_مذاكرة الدقائق لازم موجبة");
        List<Map<String, Object>> subjects =
                (List<Map<String, Object>>) m.get("subjects");
        int idx = indexOf(titlesOf(subjects, "عنوان"), subject,
                "مادة مذاكرة");
        subjects.get(idx).put("منجز", norm(
                num(subjects.get(idx).get("منجز")) + num(minutes)));
        redraw(m);
        fire(m, studyOut(m));
        return studyOut(m);
    }
    public static Object studyPlanValue(Object view) {
        return studyOut(handle(view, "خطة_مذاكرة_أسبوعية",
                "قيمة_خطة_مذاكرة"));
    }
    public static Object logStudyMinutes(Object view, Object subject,
                                         Object minutes) {
        return logStudyState(handle(view, "خطة_مذاكرة_أسبوعية",
                "سجل_مذاكرة"), subject, minutes);
    }
    public static Object studyPlanProgress(Object view) {
        return studyProgressState(handle(view,
                "خطة_مذاكرة_أسبوعية", "تقدم_خطة_مذاكرة"));
    }
    public static Object weakestStudySubject(Object view) {
        return weakestSubjectState(handle(view,
                "خطة_مذاكرة_أسبوعية", "اضعف_مادة_خطة"));
    }
    public static Object updateStudyPlan(Object view, Object value) {
        Map<String, Object> m = handle(view, "خطة_مذاكرة_أسبوعية",
                "حدث_خطة_مذاكرة");
        m.put("subjects", validateStudyPlan(value));
        redraw(m);
        fire(m, studyOut(m));
        return studyOut(m);
    }

    // ---------------- دراسة: اختبار قصير ----------------
    @SuppressWarnings("unchecked")
    private static boolean quizFinishedState(Map<String, Object> m) {
        return num(m.get("current"))
                >= ((List<Object>) m.get("questions")).size();
    }
    @SuppressWarnings("unchecked")
    private static long quizCorrectState(Map<String, Object> m) {
        List<Map<String, Object>> questions =
                (List<Map<String, Object>>) m.get("questions");
        List<Object> answers = (List<Object>) m.get("answers");
        long correct = 0;
        for (int i = 0; i < answers.size() && i < questions.size(); i++)
            if (num(answers.get(i))
                    == num(questions.get(i).get("صحيح"))) correct++;
        return correct;
    }
    @SuppressWarnings("unchecked")
    private static Map<String, Object> quizOut(
            Map<String, Object> m) {
        List<Map<String, Object>> questions =
                (List<Map<String, Object>>) m.get("questions");
        Map<String, Object> o = new LinkedHashMap<>();
        o.put("رقم", m.get("current"));
        o.put("عدد", (long) questions.size());
        if (quizFinishedState(m)) {
            o.put("سؤال", "");
            o.put("خيارات", new ArrayList<>());
        } else {
            Map<String, Object> q =
                    questions.get((int) num(m.get("current")));
            o.put("سؤال", q.get("سؤال"));
            o.put("خيارات",
                    new ArrayList<>((List<Object>) q.get("خيارات")));
        }
        o.put("صح", quizCorrectState(m));
        o.put("انتهى", quizFinishedState(m));
        return o;
    }
    public static Object interactiveQuiz(ViewGroup parent,
                                         Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "اختبار_قصير_تفاعلي");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("questions", validateQuiz(a[0]));
        m.put("current", 0L);
        m.put("answers", new ArrayList<>());
        LinearLayout box = shell(parent, "اختبار_قصير_تفاعلي",
                "check_circle", "اختبار قصير", m, cb[0]);
        final Map<String, Object> st = stOf(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            Map<String, Object> o = quizOut(st);
            if (Boolean.TRUE.equals(o.get("انتهى"))) {
                Map<String, Object> result = quizResultState(st);
                addText(body, "انتهى الاختبار: "
                        + text(result.get("صح")) + " من "
                        + text(result.get("عدد")) + "  ("
                        + text(result.get("نسبة")) + "%)",
                        16f, SahlUI.TEXT, true);
                LinearLayout r = pillRow(body);
                addPill(r, "إعادة", true, () -> resetQuizState(st));
            } else {
                addText(body, "سؤال " + (num(o.get("رقم")) + 1)
                        + " من " + text(o.get("عدد")),
                        12.5f, SahlUI.TEXT_DIM, false);
                addText(body, text(o.get("سؤال")), 16f,
                        SahlUI.TEXT, true);
                List<Object> options = (List<Object>) o.get("خيارات");
                for (int i = 0; i < options.size(); i++) {
                    final int idx = i;
                    addRow(body, "touch_app", text(options.get(i)),
                            "", PALETTE[i % PALETTE.length],
                            () -> answerQuizState(st, idx));
                }
            }
        });
        redraw(st);
        return box;
    }
    @SuppressWarnings("unchecked")
    private static Object answerQuizState(Map<String, Object> m,
                                          Object choice) {
        if (quizFinishedState(m)) throw new RuntimeException(
                "الاختبار القصير انتهى — صفره عشان تعيد");
        List<Map<String, Object>> questions =
                (List<Map<String, Object>>) m.get("questions");
        Map<String, Object> q =
                questions.get((int) num(m.get("current")));
        List<Object> options = (List<Object>) q.get("خيارات");
        List<String> titles = new ArrayList<>();
        for (Object o : options) titles.add(text(o));
        int idx = choice instanceof String
                && titles.contains(choice)
                ? titles.indexOf(choice)
                : indexOf(titles, choice, "خيار إجابة");
        if (choice instanceof Number
                && (num(choice) < 0 || num(choice) >= options.size()))
            throw new RuntimeException(
                    "رقم خيار الإجابة بره خيارات السؤال");
        ((List<Object>) m.get("answers")).add((long) idx);
        m.put("current", (long) num(m.get("current")) + 1);
        redraw(m);
        fire(m, quizOut(m));
        return quizOut(m);
    }
    @SuppressWarnings("unchecked")
    private static Map<String, Object> quizResultState(
            Map<String, Object> m) {
        List<Object> questions = (List<Object>) m.get("questions");
        Map<String, Object> o = new LinkedHashMap<>();
        o.put("صح", quizCorrectState(m));
        o.put("عدد", (long) questions.size());
        o.put("أجبت", (long) ((List<Object>) m.get("answers")).size());
        o.put("نسبة", quizScorePercent(quizCorrectState(m),
                questions.size()));
        o.put("انتهى", quizFinishedState(m));
        return o;
    }
    private static Object resetQuizState(Map<String, Object> m) {
        m.put("current", 0L);
        m.put("answers", new ArrayList<>());
        redraw(m);
        fire(m, quizOut(m));
        return quizOut(m);
    }
    public static Object quizValue(Object view) {
        return quizOut(handle(view, "اختبار_قصير_تفاعلي",
                "قيمة_اختبار_قصير"));
    }
    public static Object answerQuiz(Object view, Object choice) {
        return answerQuizState(handle(view, "اختبار_قصير_تفاعلي",
                "اجب_اختبار_قصير"), choice);
    }
    public static Object quizResult(Object view) {
        return quizResultState(handle(view, "اختبار_قصير_تفاعلي",
                "نتيجة_اختبار_قصير"));
    }
    public static Object resetQuiz(Object view) {
        return resetQuizState(handle(view, "اختبار_قصير_تفاعلي",
                "صفر_اختبار_قصير"));
    }
    public static Object isQuizFinished(Object view) {
        return quizFinishedState(handle(view, "اختبار_قصير_تفاعلي",
                "هل_انتهى_اختبار"));
    }

    // ---------------- سفر: خط سير ----------------
    private static Map<String, Object> itineraryOut(
            Map<String, Object> m) {
        Map<String, Object> o = new LinkedHashMap<>();
        o.put("حالي", m.get("current"));
        o.put("محطات", copyList(m.get("stops")));
        return o;
    }
    private static Object itineraryFire(Map<String, Object> m) {
        redraw(m);
        fire(m, itineraryOut(m));
        return itineraryOut(m);
    }
    public static Object dailyTripItinerary(ViewGroup parent,
                                            Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "خط_سير_رحلة_يومي");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("stops", validateItinerary(a[0]));
        m.put("current", 0L);
        LinearLayout box = shell(parent, "خط_سير_رحلة_يومي",
                "map", "خط سير اليوم", m, cb[0]);
        final Map<String, Object> st = stOf(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            addText(body, "التقدم "
                    + text(itineraryProgressState(st)) + "%",
                    13.5f, SahlUI.TEXT_DIM, false);
            List<Map<String, Object>> stops =
                    (List<Map<String, Object>>) st.get("stops");
            for (int i = 0; i < stops.size(); i++) {
                final int idx = i;
                Map<String, Object> s = stops.get(i);
                boolean done = Boolean.TRUE.equals(s.get("مكتملة"));
                boolean current = i == (int) num(st.get("current"));
                addRow(body, done ? "check_circle"
                                : current ? "location_on" : "schedule",
                        text(s.get("وقت")) + "  "
                                + text(s.get("عنوان")),
                        num(s.get("مدة")) > 0
                                ? text(s.get("مدة")) + " د" : "",
                        done ? PALETTE[0] : PALETTE[i % PALETTE.length],
                        () -> completeStopState(st, idx));
            }
            addText(body, "اضغط محطة لإكمالها",
                    12.5f, SahlUI.TEXT_DIM, false);
        });
        redraw(st);
        return box;
    }
    @SuppressWarnings("unchecked")
    private static Object completeStopState(Map<String, Object> m,
                                            Object stop) {
        List<Map<String, Object>> stops =
                (List<Map<String, Object>>) m.get("stops");
        int idx = stop == null ? (int) num(m.get("current"))
                : indexOf(titlesOf(stops, "عنوان"), stop,
                        "محطة رحلة");
        if (idx >= stops.size()) throw new RuntimeException(
                "محطات الرحلة كلها مكتملة");
        stops.get(idx).put("مكتملة", true);
        int next = stops.size();
        for (int i = 0; i < stops.size(); i++)
            if (!Boolean.TRUE.equals(stops.get(i).get("مكتملة"))) {
                next = i;
                break;
            }
        m.put("current", (long) next);
        return itineraryFire(m);
    }
    @SuppressWarnings("unchecked")
    private static Object itineraryProgressState(
            Map<String, Object> m) {
        List<Map<String, Object>> stops =
                (List<Map<String, Object>>) m.get("stops");
        long done = 0;
        for (Map<String, Object> s : stops)
            if (Boolean.TRUE.equals(s.get("مكتملة"))) done++;
        return goalPercent(done, stops.size());
    }
    public static Object itineraryValue(Object view) {
        return itineraryOut(handle(view, "خط_سير_رحلة_يومي",
                "قيمة_خط_سير"));
    }
    public static Object completeTripStop(Object view) {
        return completeStopState(handle(view, "خط_سير_رحلة_يومي",
                "اكمل_محطة_رحلة"), null);
    }
    public static Object completeTripStop(Object view, Object stop) {
        return completeStopState(handle(view, "خط_سير_رحلة_يومي",
                "اكمل_محطة_رحلة"), stop);
    }
    @SuppressWarnings("unchecked")
    public static Object selectTripStop(Object view, Object stop) {
        Map<String, Object> m = handle(view, "خط_سير_رحلة_يومي",
                "اختر_محطة_رحلة");
        List<Map<String, Object>> stops =
                (List<Map<String, Object>>) m.get("stops");
        int idx = indexOf(titlesOf(stops, "عنوان"), stop,
                "محطة رحلة");
        if (idx != (int) num(m.get("current"))) {
            m.put("current", (long) idx);
            return itineraryFire(m);
        }
        return itineraryOut(m);
    }
    public static Object itineraryProgress(Object view) {
        return itineraryProgressState(handle(view,
                "خط_سير_رحلة_يومي", "تقدم_خط_سير"));
    }
    @SuppressWarnings("unchecked")
    public static Object currentTripStop(Object view) {
        Map<String, Object> m = handle(view, "خط_سير_رحلة_يومي",
                "محطة_رحلة_حالية");
        List<Map<String, Object>> stops =
                (List<Map<String, Object>>) m.get("stops");
        int current = (int) num(m.get("current"));
        if (current >= stops.size()) return "";
        return stops.get(current).get("عنوان");
    }

    // ---------------- سفر: حزم ----------------
    @SuppressWarnings("unchecked")
    private static List<Object> packingOut(Map<String, Object> m) {
        return copyList(m.get("items"));
    }
    public static Object travelPackingList(ViewGroup parent,
                                           Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "قائمة_حزم_سفر");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("items", validatePacking(a[0]));
        LinearLayout box = shell(parent, "قائمة_حزم_سفر",
                "folder_open", "حزم السفر", m, cb[0]);
        final Map<String, Object> st = stOf(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            st.put("percent", packingProgressState(st));
            addBar(body, st, "حزم السفر");
            addText(body, "اتحزم " + text(packingProgressState(st))
                    + "%", 13.5f, SahlUI.TEXT_DIM, false);
            List<Map<String, Object>> items =
                    (List<Map<String, Object>>) st.get("items");
            for (int i = 0; i < items.size(); i++) {
                final int idx = i;
                Map<String, Object> item = items.get(i);
                boolean packed = Boolean.TRUE.equals(
                        item.get("محزوم"));
                addRow(body, packed ? "check_circle" : "apps",
                        text(item.get("عنوان")),
                        text(item.get("فئة")),
                        packed ? PALETTE[0]
                                : PALETTE[i % PALETTE.length],
                        () -> togglePackingState(st, idx));
            }
        });
        redraw(st);
        return box;
    }
    @SuppressWarnings("unchecked")
    private static Object packingProgressState(
            Map<String, Object> m) {
        List<Map<String, Object>> items =
                (List<Map<String, Object>>) m.get("items");
        long packed = 0;
        for (Map<String, Object> i : items)
            if (Boolean.TRUE.equals(i.get("محزوم"))) packed++;
        return goalPercent(packed, items.size());
    }
    @SuppressWarnings("unchecked")
    private static Object togglePackingState(Map<String, Object> m,
                                             Object item) {
        List<Map<String, Object>> items =
                (List<Map<String, Object>>) m.get("items");
        int idx = indexOf(titlesOf(items, "عنوان"), item,
                "عنصر حزم");
        items.get(idx).put("محزوم",
                !Boolean.TRUE.equals(items.get(idx).get("محزوم")));
        redraw(m);
        fire(m, packingOut(m));
        return packingOut(m);
    }
    public static Object packingValue(Object view) {
        return packingOut(handle(view, "قائمة_حزم_سفر",
                "قيمة_حزم_سفر"));
    }
    public static Object togglePackingItem(Object view, Object item) {
        return togglePackingState(handle(view, "قائمة_حزم_سفر",
                "بدل_حزم_عنصر"), item);
    }
    @SuppressWarnings("unchecked")
    public static Object setPackingItem(Object view, Object item,
                                        Object packed) {
        Map<String, Object> m = handle(view, "قائمة_حزم_سفر",
                "عين_حزم_عنصر");
        List<Map<String, Object>> items =
                (List<Map<String, Object>>) m.get("items");
        int idx = indexOf(titlesOf(items, "عنوان"), item,
                "عنصر حزم");
        boolean next = Boolean.TRUE.equals(packed);
        if (!Boolean.valueOf(next).equals(items.get(idx).get("محزوم"))) {
            items.get(idx).put("محزوم", next);
            redraw(m);
            fire(m, packingOut(m));
        }
        return packingOut(m);
    }
    public static Object addPackingItem(Object view, Object title) {
        return addPackingItem(view, title, "عام");
    }
    @SuppressWarnings("unchecked")
    public static Object addPackingItem(Object view, Object title,
                                        Object category) {
        Map<String, Object> m = handle(view, "قائمة_حزم_سفر",
                "ضف_عنصر_حزم");
        String name = text(title).trim();
        if (name.isEmpty()) throw new RuntimeException(
                "ضف_عنصر_حزم العنوان فاضي");
        List<Map<String, Object>> items =
                (List<Map<String, Object>>) m.get("items");
        if (titlesOf(items, "عنوان").contains(name))
            throw new RuntimeException(
                    "عنصر حزم موجود أصلاً «" + name + "»");
        if (items.size() >= 60) throw new RuntimeException(
                "قائمة_حزم_سفر آخرها 60 عنصراً");
        String cat = text(category).trim();
        Map<String, Object> o = new LinkedHashMap<>();
        o.put("عنوان", name);
        o.put("فئة", cat.isEmpty() ? "عام" : cat);
        o.put("محزوم", false);
        items.add(o);
        redraw(m);
        fire(m, packingOut(m));
        return packingOut(m);
    }
    public static Object packingProgress(Object view) {
        return packingProgressState(handle(view, "قائمة_حزم_سفر",
                "تقدم_حزم_سفر"));
    }
    @SuppressWarnings("unchecked")
    public static Object missingPackingItems(Object view) {
        Map<String, Object> m = handle(view, "قائمة_حزم_سفر",
                "عناصر_ناقصة_حزم");
        List<Object> out = new ArrayList<>();
        for (Map<String, Object> i
                : (List<Map<String, Object>>) m.get("items"))
            if (!Boolean.TRUE.equals(i.get("محزوم")))
                out.add(i.get("عنوان"));
        return out;
    }

    // ---------------- سفر: بطاقة صعود ----------------
    private static Map<String, Object> boardingOut(
            Map<String, Object> m) {
        Map<String, Object> o = new LinkedHashMap<>();
        o.put("راكب", m.get("passenger"));
        o.put("رحلة", m.get("flight"));
        o.put("من", m.get("origin"));
        o.put("الى", m.get("dest"));
        o.put("بوابة", m.get("gate"));
        o.put("مقعد", m.get("seat"));
        o.put("دقائق", m.get("minutes"));
        o.put("حالة", boardingStatus(m.get("minutes")));
        o.put("مسجل", m.get("checked"));
        return o;
    }
    private static Object boardingFire(Map<String, Object> m) {
        redraw(m);
        fire(m, boardingOut(m));
        return boardingOut(m);
    }
    public static Object flightBoardingPass(ViewGroup parent,
                                            Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 6, 7, "بطاقة_صعود_طائرة");
        String passenger = text(a[0]).trim();
        String flight = text(a[1]).trim();
        String origin = text(a[2]).trim();
        String dest = text(a[3]).trim();
        if (passenger.isEmpty() || flight.isEmpty()
                || origin.isEmpty() || dest.isEmpty())
            throw new RuntimeException(
                    "بطاقة_صعود_طائرة محتاجة راكب ورحلة ومن وإلى");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("passenger", passenger);
        m.put("flight", flight);
        m.put("origin", origin);
        m.put("dest", dest);
        m.put("gate", text(a[4]).trim());
        m.put("seat", text(a[5]).trim());
        m.put("minutes", a.length > 6 ? (long) num(a[6]) : 90L);
        m.put("checked", false);
        LinearLayout box = shell(parent, "بطاقة_صعود_طائرة",
                "rocket_launch", "بطاقة صعود " + flight, m, cb[0]);
        final Map<String, Object> st = stOf(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            addText(body, text(st.get("origin")) + "  ←  "
                    + text(st.get("dest")), 18f, SahlUI.TEXT, true);
            addRow(body, "person", text(st.get("passenger")),
                    "مقعد " + text(st.get("seat")), PALETTE[0], null);
            addRow(body, "location_on",
                    "بوابة " + text(st.get("gate")),
                    text(boardingStatus(st.get("minutes"))),
                    PALETTE[3], null);
            addText(body, "باقي " + text(st.get("minutes"))
                    + " دقيقة على الصعود"
                    + (Boolean.TRUE.equals(st.get("checked"))
                            ? " — مسجل" : " — مش مسجل بعد"),
                    13.5f, SahlUI.TEXT_DIM, false);
            LinearLayout r = pillRow(body);
            addPill(r, Boolean.TRUE.equals(st.get("checked"))
                    ? "إلغاء التسجيل" : "سجل صعود", true, () -> {
                st.put("checked",
                        !Boolean.TRUE.equals(st.get("checked")));
                boardingFire(st);
            });
            addPill(r, "نقص 15 دقيقة", false, () -> {
                st.put("minutes", (long) num(st.get("minutes")) - 15);
                boardingFire(st);
            });
        });
        redraw(st);
        return box;
    }
    public static Object boardingPassValue(Object view) {
        return boardingOut(handle(view, "بطاقة_صعود_طائرة",
                "قيمة_بطاقة_صعود"));
    }
    public static Object setBoardingGate(Object view, Object gate) {
        Map<String, Object> m = handle(view, "بطاقة_صعود_طائرة",
                "عين_بوابة_صعود");
        String next = text(gate).trim();
        if (next.isEmpty()) throw new RuntimeException(
                "عين_بوابة_صعود البوابة فاضية");
        if (!next.equals(text(m.get("gate")))) {
            m.put("gate", next);
            return boardingFire(m);
        }
        return boardingOut(m);
    }
    public static Object setBoardingMinutes(Object view,
                                            Object minutes) {
        Map<String, Object> m = handle(view, "بطاقة_صعود_طائرة",
                "عين_دقائق_صعود");
        long next = (long) num(minutes);
        if (next != (long) num(m.get("minutes"))) {
            m.put("minutes", next);
            return boardingFire(m);
        }
        return boardingOut(m);
    }
    public static Object boardingPassStatus(Object view) {
        return boardingStatus(handle(view, "بطاقة_صعود_طائرة",
                "حالة_صعود_طائرة").get("minutes"));
    }
    public static Object toggleBoardingCheckin(Object view) {
        Map<String, Object> m = handle(view, "بطاقة_صعود_طائرة",
                "بدل_تسجيل_صعود");
        m.put("checked", !Boolean.TRUE.equals(m.get("checked")));
        return boardingFire(m);
    }
    public static Object isBoardingCheckedIn(Object view) {
        return handle(view, "بطاقة_صعود_طائرة",
                "هل_مسجل_صعود").get("checked");
    }

    // ---------------- سفر: محول وحدات ----------------
    private static final Map<String, String[]> UNIT_LABELS =
            new LinkedHashMap<>();
    static {
        UNIT_LABELS.put("كم_ميل", new String[]{"كيلومتر", "ميل"});
        UNIT_LABELS.put("ميل_كم", new String[]{"ميل", "كيلومتر"});
        UNIT_LABELS.put("كجم_رطل", new String[]{"كيلوجرام", "رطل"});
        UNIT_LABELS.put("رطل_كجم", new String[]{"رطل", "كيلوجرام"});
        UNIT_LABELS.put("مئوي_فهرنهايت",
                new String[]{"درجة مئوية", "فهرنهايت"});
        UNIT_LABELS.put("فهرنهايت_مئوي",
                new String[]{"فهرنهايت", "درجة مئوية"});
        UNIT_LABELS.put("كم_ساعة_ميل_ساعة",
                new String[]{"كم/ساعة", "ميل/ساعة"});
        UNIT_LABELS.put("ميل_ساعة_كم_ساعة",
                new String[]{"ميل/ساعة", "كم/ساعة"});
        UNIT_LABELS.put("لتر_جالون", new String[]{"لتر", "جالون"});
        UNIT_LABELS.put("جالون_لتر", new String[]{"جالون", "لتر"});
        UNIT_LABELS.put("متر_قدم", new String[]{"متر", "قدم"});
        UNIT_LABELS.put("قدم_متر", new String[]{"قدم", "متر"});
    }
    private static Map<String, Object> unitsOut(
            Map<String, Object> m) {
        String[] labels = UNIT_LABELS.get(text(m.get("kind")));
        Map<String, Object> o = new LinkedHashMap<>();
        o.put("نوع", m.get("kind"));
        o.put("قيمة", m.get("value"));
        o.put("من", labels[0]);
        o.put("الى", labels[1]);
        o.put("نتيجة", travelUnitConvert(m.get("kind"),
                m.get("value")));
        return o;
    }
    private static Object unitsFire(Map<String, Object> m) {
        redraw(m);
        fire(m, unitsOut(m));
        return unitsOut(m);
    }
    public static Object travelUnitConverter(ViewGroup parent,
                                             Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 0, 2, "محول_وحدات_سفر");
        String kind = a.length > 0 ? text(a[0]).trim() : "كم_ميل";
        if (!UNIT_LABELS.containsKey(kind))
            throw new RuntimeException(
                    "محول_وحدات_سفر نوع التحويل مش معروف «"
                            + kind + "»");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("kind", kind);
        m.put("value", a.length > 1 ? norm(num(a[1])) : 100L);
        LinearLayout box = shell(parent, "محول_وحدات_سفر",
                "tune", "محول وحدات سفر", m, cb[0]);
        final Map<String, Object> st = stOf(box);
        st.put("__redraw", (Runnable) () -> {
            LinearLayout body = bodyOf(st);
            body.removeAllViews();
            Map<String, Object> o = unitsOut(st);
            addText(body, text(o.get("قيمة")) + " " + text(o.get("من"))
                    + " = " + text(o.get("نتيجة")) + " "
                    + text(o.get("الى")), 16f, SahlUI.TEXT, true);
            LinearLayout r = pillRow(body);
            for (String k : UNIT_LABELS.keySet())
                addPill(r, k.replace('_', ' '),
                        k.equals(text(st.get("kind"))), () -> {
                            st.put("kind", k);
                            unitsFire(st);
                        });
            LinearLayout r2 = pillRow(body);
            addPill(r2, "+10", false, () -> {
                st.put("value", norm(num(st.get("value")) + 10));
                unitsFire(st);
            });
            addPill(r2, "100", true, () -> {
                st.put("value", 100L);
                unitsFire(st);
            });
        });
        redraw(st);
        return box;
    }
    public static Object unitConverterValue(Object view) {
        return unitsOut(handle(view, "محول_وحدات_سفر",
                "قيمة_محول_وحدات"));
    }
    public static Object setUnitValue(Object view, Object value) {
        Map<String, Object> m = handle(view, "محول_وحدات_سفر",
                "عين_قيمة_وحدات");
        Object next = norm(num(value));
        if (!next.equals(m.get("value"))) {
            m.put("value", next);
            return unitsFire(m);
        }
        return unitsOut(m);
    }
    public static Object setUnitKind(Object view, Object kind) {
        Map<String, Object> m = handle(view, "محول_وحدات_سفر",
                "بدل_نوع_وحدات");
        String next = text(kind).trim();
        if (!UNIT_LABELS.containsKey(next))
            throw new RuntimeException(
                    "بدل_نوع_وحدات نوع التحويل مش معروف «"
                            + next + "»");
        if (!next.equals(text(m.get("kind")))) {
            m.put("kind", next);
            return unitsFire(m);
        }
        return unitsOut(m);
    }
    public static Object unitConverterResult(Object view) {
        Map<String, Object> m = handle(view, "محول_وحدات_سفر",
                "نتيجة_وحدات");
        return travelUnitConvert(m.get("kind"), m.get("value"));
    }
}
