package com.sahl.runtime;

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
import android.text.InputType;
import android.text.TextWatcher;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;
import android.widget.EditText;
import android.widget.HorizontalScrollView;
import android.widget.LinearLayout;
import android.widget.SeekBar;
import android.widget.TextView;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.Comparator;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * موجة 40 — أندرويد وتصميم: رسوم متقدمة (رادار/تشتت/شموع/منطقة)،
 * عرض تقويم شهري، لوحة كانبان، متصفح ملفات بشجرة معطاة، تحكم
 * وسائط، موجة صوتية، جدول بيانات بترتيب، شجرة عناصر، لوحة
 * ألوان، إدخال رمز تحقق، ولوحة توقيع باللمس.
 * نفس دلالات sahl_lang/wave40_android.py.
 * حدود: تحكم_وسائط واجهة حالة وردود مش مشغل صوت (التشغيل
 * الحقيقي فيديو/شغل_صوت)؛ متصفح_ملفات بيعرض شجرة معطاة مش
 * نظام ملفات الجهاز (ده اختر_ملف SAF)؛ لوحة_توقيع بتحتفظ
 * بعدد الخطوط بس مش صورة محفوظة.
 */
public final class SahlWave40 {
    private SahlWave40() {}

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
            if (kind.equals(m.get("__ui40"))) return m;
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
    private static int indexOf(List<Map<String, Object>> items,
                               Object value, String label, String key) {
        if (value instanceof String
                && !text(value).trim().matches("-?\\d+")) {
            for (int i = 0; i < items.size(); i++)
                if (text(value).equals(text(items.get(i).get(key))))
                    return i;
            throw new RuntimeException(
                    label + " مش موجود «" + text(value) + "»");
        }
        return Math.max(0, Math.min(items.size() - 1,
                (int) num(value)));
    }

    // ---------------- دوال نقية (مفسر = Java بالحرف) ----------------
    public static Object daysInMonth(Object year, Object month) {
        long y = (long) num(year), m = (long) num(month);
        if (m < 1 || m > 12) return 0L;
        if (m == 2) {
            boolean leap = y % 4 == 0 && (y % 100 != 0 || y % 400 == 0);
            return leap ? 29L : 28L;
        }
        return (m == 4 || m == 6 || m == 9 || m == 11) ? 30L : 31L;
    }
    public static Object firstWeekday(Object year, Object month) {
        long y = (long) num(year), m = (long) num(month);
        if (m < 1 || m > 12) return -1L;
        int[] t = {0, 3, 2, 5, 0, 3, 5, 1, 4, 6, 2, 4};
        long yy = m < 3 ? y - 1 : y;
        long sun0 = Math.floorMod(
                yy + yy / 4 - yy / 100 + yy / 400 + t[(int) m - 1] + 1,
                7);
        return (sun0 + 6) % 7;
    }
    public static Object formatSize(Object bytes) {
        double n = Math.max(0, num(bytes));
        String[] units = {"B", "KB", "MB", "GB", "TB"};
        int i = 0;
        while (n >= 1024 && i < units.length - 1) { n /= 1024; i++; }
        if (i == 0) return (long) n + " B";
        double rounded = Math.floor(n * 10 + 0.5) / 10;
        String s = rounded == Math.floor(rounded)
                ? String.valueOf((long) rounded)
                : String.format(java.util.Locale.US, "%.1f", rounded);
        return s + " " + units[i];
    }
    public static Object percentChange(Object oldV, Object newV) {
        double o = num(oldV), n = num(newV);
        if (o == 0) return n == 0 ? 0L : (n > 0 ? 100L : -100L);
        double v = n >= o
                ? Math.floor((n - o) / Math.abs(o) * 1000 + 0.5) / 10
                : -Math.floor((o - n) / Math.abs(o) * 1000 + 0.5) / 10;
        return norm(v);
    }
    public static Object android40Components() {
        return new ArrayList<>(Arrays.asList(
                "رسم_رادار", "رسم_تشتت", "رسم_شموع", "رسم_منطقة",
                "عرض_تقويم", "لوحة_كانبان", "متصفح_ملفات",
                "تحكم_وسائط", "موجة_صوتية", "جدول_بيانات",
                "شجرة_عناصر", "لوحة_ألوان", "إدخال_رمز",
                "لوحة_توقيع"));
    }

    // ---------------- تحقق مدخلات ----------------
    private static List<Object> nums(Object value, int lo, int hi,
                                     String error) {
        if (!(value instanceof List)
                || ((List<?>) value).size() < lo
                || ((List<?>) value).size() > hi)
            throw new RuntimeException(error);
        List<Object> out = new ArrayList<>();
        for (Object v : (List<?>) value) out.add(norm(num(v)));
        return out;
    }
    private static List<Object> labelsOf(Object labels, int count,
                                         String name) {
        List<Object> out = new ArrayList<>();
        if (labels == null) {
            for (int i = 0; i < count; i++) out.add(String.valueOf(i + 1));
            return out;
        }
        if (!(labels instanceof List)
                || ((List<?>) labels).size() != count)
            throw new RuntimeException(
                    name + " التسميات لازم تكون بعدد القيم نفسه");
        for (Object l : (List<?>) labels) out.add(text(l));
        return out;
    }
    private static List<Map<String, Object>> validateScatter(
            Object value) {
        if (!(value instanceof List)
                || ((List<?>) value).isEmpty()
                || ((List<?>) value).size() > 100)
            throw new RuntimeException(
                    "رسم_تشتت بياخد من نقطة لـ100 نقطة: "
                    + "رسم_تشتت([[1، 2]، [3، 5]])");
        List<Map<String, Object>> out = new ArrayList<>();
        for (Object p : (List<?>) value) {
            double x, y;
            if (p instanceof Map) {
                Map<?, ?> pm = (Map<?, ?>) p;
                x = num(pm.containsKey("س") ? pm.get("س") : pm.get("x"));
                y = num(pm.containsKey("ص") ? pm.get("ص") : pm.get("y"));
            } else if (p instanceof List && ((List<?>) p).size() >= 2) {
                x = num(((List<?>) p).get(0));
                y = num(((List<?>) p).get(1));
            } else {
                throw new RuntimeException(
                        "نقطة تشتت لازم [س، ص] أو {\"س\": 1، \"ص\": 2}");
            }
            Map<String, Object> pt = new LinkedHashMap<>();
            pt.put("س", norm(x));
            pt.put("ص", norm(y));
            out.add(pt);
        }
        return out;
    }
    private static List<Map<String, Object>> validateCandles(
            Object value) {
        if (!(value instanceof List)
                || ((List<?>) value).isEmpty()
                || ((List<?>) value).size() > 60)
            throw new RuntimeException(
                    "رسم_شموع بياخد من شمعة لـ60 شمعة OHLC");
        List<Map<String, Object>> out = new ArrayList<>();
        for (Object c : (List<?>) value) {
            double o, h, lo, cl;
            if (c instanceof Map) {
                Map<?, ?> cm = (Map<?, ?>) c;
                o = num(cm.containsKey("فتح") ? cm.get("فتح")
                        : cm.get("open"));
                h = num(cm.containsKey("أعلى") ? cm.get("أعلى")
                        : cm.get("high"));
                lo = num(cm.containsKey("أدنى") ? cm.get("أدنى")
                        : cm.get("low"));
                cl = num(cm.containsKey("إغلاق") ? cm.get("إغلاق")
                        : cm.get("close"));
            } else if (c instanceof List && ((List<?>) c).size() >= 4) {
                List<?> cl2 = (List<?>) c;
                o = num(cl2.get(0)); h = num(cl2.get(1));
                lo = num(cl2.get(2)); cl = num(cl2.get(3));
            } else {
                throw new RuntimeException(
                        "شمعة لازم {فتح، أعلى، أدنى، إغلاق} أو "
                        + "[فتح، أعلى، أدنى، إغلاق]");
            }
            if (h < Math.max(o, cl) || lo > Math.min(o, cl) || h < lo)
                throw new RuntimeException(
                        "شمعة غلط: الأعلى لازم يغطي الفتح والإغلاق "
                        + "والأدنى تحت الاتنين");
            Map<String, Object> candle = new LinkedHashMap<>();
            candle.put("فتح", norm(o));
            candle.put("أعلى", norm(h));
            candle.put("أدنى", norm(lo));
            candle.put("إغلاق", norm(cl));
            out.add(candle);
        }
        return out;
    }
    private static List<Map<String, Object>> validateKanban(
            Object value) {
        if (!(value instanceof List)
                || ((List<?>) value).isEmpty()
                || ((List<?>) value).size() > 6)
            throw new RuntimeException(
                    "لوحة_كانبان بتاخد من عمود لـ6 أعمدة: "
                    + "[{\"عنوان\": \"جديد\"، \"بطاقات\": [\"مهمة\"]}]");
        List<Map<String, Object>> out = new ArrayList<>();
        Set<String> seen = new HashSet<>(), titles = new HashSet<>();
        for (Object colObj : (List<?>) value) {
            if (!(colObj instanceof Map))
                throw new RuntimeException(
                        "عمود كانبان لازم قاموس {عنوان، بطاقات}");
            Map<?, ?> col = (Map<?, ?>) colObj;
            String title = text(col.containsKey("عنوان")
                    ? col.get("عنوان") : col.get("title"));
            if (title.isEmpty())
                throw new RuntimeException("عمود كانبان من غير عنوان");
            if (!titles.add(title))
                throw new RuntimeException("أعمدة كانبان بعناوين مكررة");
            Object cardsRaw = col.containsKey("بطاقات")
                    ? col.get("بطاقات") : col.get("cards");
            if (cardsRaw == null) cardsRaw = new ArrayList<>();
            if (!(cardsRaw instanceof List)
                    || ((List<?>) cardsRaw).size() > 50)
                throw new RuntimeException(
                        "بطاقات عمود كانبان قائمة لحد 50 بطاقة");
            List<Object> cards = new ArrayList<>();
            for (Object card : (List<?>) cardsRaw) {
                String name = card instanceof Map
                        ? text(((Map<?, ?>) card).containsKey("عنوان")
                                ? ((Map<?, ?>) card).get("عنوان")
                                : ((Map<?, ?>) card).get("title"))
                        : text(card);
                if (name.isEmpty())
                    throw new RuntimeException(
                            "بطاقة كانبان من غير عنوان");
                if (!seen.add(name))
                    throw new RuntimeException(
                            "بطاقة كانبان مكررة «" + name
                            + "» — العناوين لازم تكون فريدة عشان النقل بالاسم");
                cards.add(name);
            }
            Map<String, Object> column = new LinkedHashMap<>();
            column.put("عنوان", title);
            column.put("بطاقات", cards);
            out.add(column);
        }
        return out;
    }
    private static List<Map<String, Object>> validateFiles(
            Object value, int depth) {
        if (depth > 8)
            throw new RuntimeException(
                    "متصفح_ملفات عمق المجلدات لحد 8 مستويات");
        if (!(value instanceof List)
                || ((List<?>) value).isEmpty()
                || ((List<?>) value).size() > 50)
            throw new RuntimeException(
                    "متصفح_ملفات بياخد من عنصر لـ50 عنصراً في المستوى: "
                    + "[{\"اسم\": \"صور\"، \"نوع\": \"مجلد\"، \"أبناء\": []}]");
        List<Map<String, Object>> out = new ArrayList<>();
        Set<String> names = new HashSet<>();
        for (Object eObj : (List<?>) value) {
            if (!(eObj instanceof Map))
                throw new RuntimeException(
                        "عنصر ملفات لازم قاموس {اسم، نوع، حجم؟، أبناء؟}");
            Map<?, ?> e = (Map<?, ?>) eObj;
            String name = text(e.containsKey("اسم")
                    ? e.get("اسم") : e.get("name"));
            String kind = text(e.containsKey("نوع")
                    ? e.get("نوع") : e.get("type"));
            if (kind.isEmpty()) kind = "ملف";
            if (kind.equals("folder") || kind.equals("dir"))
                kind = "مجلد";
            else if (kind.equals("file")) kind = "ملف";
            if (name.isEmpty() || name.contains("/"))
                throw new RuntimeException(
                        "عنصر ملفات من غير اسم أو اسمه فيه «/»");
            if (!names.add(name))
                throw new RuntimeException(
                        "عنصر ملفات مكرر في نفس المجلد «" + name + "»");
            if (!kind.equals("مجلد") && !kind.equals("ملف"))
                throw new RuntimeException(
                        "نوع عنصر الملفات «مجلد» أو «ملف» بس");
            Map<String, Object> item = new LinkedHashMap<>();
            item.put("اسم", name);
            item.put("نوع", kind);
            item.put("حجم", norm(Math.max(0, num(
                    e.containsKey("حجم") ? e.get("حجم")
                            : e.get("size")))));
            if (kind.equals("مجلد")) {
                Object children = e.containsKey("أبناء")
                        ? e.get("أبناء") : e.get("children");
                item.put("أبناء", children instanceof List
                        && !((List<?>) children).isEmpty()
                        ? validateFiles(children, depth + 1)
                        : new ArrayList<>());
            }
            out.add(item);
        }
        return out;
    }
    private static List<Map<String, Object>> validateTree(
            Object value, int depth, Set<String> seen) {
        if (depth > 8)
            throw new RuntimeException("شجرة_عناصر عمقها لحد 8 مستويات");
        if (!(value instanceof List)
                || ((List<?>) value).isEmpty()
                || ((List<?>) value).size() > 50)
            throw new RuntimeException(
                    "شجرة_عناصر بتاخد من عقدة لـ50 عقدة في المستوى: "
                    + "[{\"عنوان\": \"جذر\"، \"أبناء\": []}]");
        List<Map<String, Object>> out = new ArrayList<>();
        for (Object nodeObj : (List<?>) value) {
            String title;
            Object children = null;
            if (nodeObj instanceof Map) {
                Map<?, ?> node = (Map<?, ?>) nodeObj;
                title = text(node.containsKey("عنوان")
                        ? node.get("عنوان") : node.get("title"));
                children = node.containsKey("أبناء")
                        ? node.get("أبناء") : node.get("children");
            } else {
                title = text(nodeObj);
            }
            if (title.isEmpty())
                throw new RuntimeException("عقدة شجرة من غير عنوان");
            if (!seen.add(title))
                throw new RuntimeException(
                        "عقدة شجرة مكررة «" + title
                        + "» — العناوين فريدة عشان الطي بالاسم");
            Map<String, Object> node = new LinkedHashMap<>();
            node.put("عنوان", title);
            node.put("أبناء", children instanceof List
                    && !((List<?>) children).isEmpty()
                    ? validateTree(children, depth + 1, seen)
                    : new ArrayList<>());
            out.add(node);
        }
        return out;
    }
    private static List<Object> validatePalette(Object value) {
        if (!(value instanceof List)
                || ((List<?>) value).size() < 2
                || ((List<?>) value).size() > 24)
            throw new RuntimeException(
                    "لوحة_ألوان بتاخد من لونين لـ24 لوناً بصيغة #RRGGBB");
        List<Object> out = new ArrayList<>();
        for (Object c : (List<?>) value) {
            String s = text(c).trim();
            if (!s.matches("#[0-9A-Fa-f]{6}"))
                throw new RuntimeException(
                        "لون لوحة مش #RRGGBB: «" + s + "»");
            out.add(s.toUpperCase(java.util.Locale.US));
        }
        return out;
    }

    // ---------------- رسوم متقدمة (Canvas) ----------------
    private static final class ChartView extends View {
        final Map<String, Object> m;
        ChartView(Context c, Map<String, Object> m) {
            super(c);
            this.m = m;
            setContentDescription(text(m.get("__ui40")));
        }
        @Override protected void onMeasure(int w, int h) {
            int width = MeasureSpec.getSize(w);
            setMeasuredDimension(width, dp(getContext(), 210));
        }
        private Paint paint(int color, float width, boolean fill) {
            Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
            p.setColor(color);
            p.setStrokeWidth(width);
            p.setStyle(fill ? Paint.Style.FILL : Paint.Style.STROKE);
            p.setStrokeCap(Paint.Cap.ROUND);
            p.setStrokeJoin(Paint.Join.ROUND);
            return p;
        }
        @SuppressWarnings("unchecked")
        @Override protected void onDraw(Canvas canvas) {
            super.onDraw(canvas);
            String kind = text(m.get("__ui40"));
            float w = getWidth(), h = getHeight();
            float pad = dp(getContext(), 18);
            int accent = SahlUI.ACCENT, dim = SahlUI.TEXT_DIM;
            int grid = SahlUI.OUTLINE;
            if (kind.equals("رسم_رادار")) {
                List<Object> vals = (List<Object>) m.get("value");
                List<Object> labs = (List<Object>) m.get("labels");
                double top = num(m.get("max"));
                float cx = w / 2, cy = h / 2;
                float r = Math.min(w, h) / 2 - pad - dp(getContext(), 8);
                int n = vals.size();
                for (int ring = 1; ring <= 3; ring++) {
                    Path p = new Path();
                    for (int i = 0; i < n; i++) {
                        double a = -Math.PI / 2 + 2 * Math.PI * i / n;
                        float x = cx + (float) Math.cos(a) * r * ring / 3;
                        float y = cy + (float) Math.sin(a) * r * ring / 3;
                        if (i == 0) p.moveTo(x, y); else p.lineTo(x, y);
                    }
                    p.close();
                    canvas.drawPath(p, paint(grid, dp(getContext(), 1),
                            false));
                }
                Path shape = new Path();
                Paint labelPaint = paint(dim, 0, true);
                labelPaint.setTextSize(dp(getContext(), 11));
                labelPaint.setTextAlign(Paint.Align.CENTER);
                labelPaint.setTypeface(SahlUI.font(false));
                for (int i = 0; i < n; i++) {
                    double a = -Math.PI / 2 + 2 * Math.PI * i / n;
                    float ex = cx + (float) Math.cos(a) * r;
                    float ey = cy + (float) Math.sin(a) * r;
                    canvas.drawLine(cx, cy, ex, ey,
                            paint(grid, dp(getContext(), 1), false));
                    float t = top <= 0 ? 0
                            : (float) (num(vals.get(i)) / top);
                    float x = cx + (float) Math.cos(a) * r * t;
                    float y = cy + (float) Math.sin(a) * r * t;
                    if (i == 0) shape.moveTo(x, y);
                    else shape.lineTo(x, y);
                    canvas.drawText(text(labs.get(i)),
                            cx + (float) Math.cos(a) * (r + dp(getContext(), 12)),
                            cy + (float) Math.sin(a) * (r + dp(getContext(), 12))
                                    + dp(getContext(), 4),
                            labelPaint);
                }
                shape.close();
                Paint fill = paint(Color.argb(70, Color.red(accent),
                        Color.green(accent), Color.blue(accent)), 0, true);
                canvas.drawPath(shape, fill);
                canvas.drawPath(shape, paint(accent, dp(getContext(), 2),
                        false));
            } else if (kind.equals("رسم_منطقة")) {
                List<Object> vals = (List<Object>) m.get("value");
                double lo = Double.MAX_VALUE, hi = -Double.MAX_VALUE;
                for (Object v : vals) {
                    lo = Math.min(lo, num(v));
                    hi = Math.max(hi, num(v));
                }
                if (hi == lo) { hi += 1; lo -= 1; }
                float plotW = w - pad * 2, plotH = h - pad * 2;
                for (int g = 0; g <= 3; g++) {
                    float y = pad + plotH * g / 3;
                    canvas.drawLine(pad, y, w - pad, y,
                            paint(grid, dp(getContext(), 1), false));
                }
                Path line = new Path(), area = new Path();
                for (int i = 0; i < vals.size(); i++) {
                    float x = pad + plotW * i / (vals.size() - 1);
                    float y = pad + plotH
                            * (float) (1 - (num(vals.get(i)) - lo)
                                    / (hi - lo));
                    if (i == 0) { line.moveTo(x, y); area.moveTo(x, h - pad); area.lineTo(x, y); }
                    else { line.lineTo(x, y); area.lineTo(x, y); }
                    canvas.drawCircle(x, y, dp(getContext(), 3),
                            paint(accent, 0, true));
                }
                area.lineTo(w - pad, h - pad);
                area.close();
                canvas.drawPath(area, paint(Color.argb(60,
                        Color.red(accent), Color.green(accent),
                        Color.blue(accent)), 0, true));
                canvas.drawPath(line, paint(accent, dp(getContext(), 2.5f),
                        false));
            } else if (kind.equals("رسم_تشتت")) {
                List<Map<String, Object>> pts =
                        (List<Map<String, Object>>) m.get("value");
                double minX = Double.MAX_VALUE, maxX = -Double.MAX_VALUE;
                double minY = Double.MAX_VALUE, maxY = -Double.MAX_VALUE;
                for (Map<String, Object> p : pts) {
                    minX = Math.min(minX, num(p.get("س")));
                    maxX = Math.max(maxX, num(p.get("س")));
                    minY = Math.min(minY, num(p.get("ص")));
                    maxY = Math.max(maxY, num(p.get("ص")));
                }
                if (maxX == minX) { maxX += 1; minX -= 1; }
                if (maxY == minY) { maxY += 1; minY -= 1; }
                for (int g = 0; g <= 3; g++) {
                    float y = pad + (h - pad * 2) * g / 3;
                    canvas.drawLine(pad, y, w - pad, y,
                            paint(grid, dp(getContext(), 1), false));
                    float x = pad + (w - pad * 2) * g / 3;
                    canvas.drawLine(x, pad, x, h - pad,
                            paint(grid, dp(getContext(), 1), false));
                }
                for (Map<String, Object> p : pts) {
                    float x = pad + (w - pad * 2)
                            * (float) ((num(p.get("س")) - minX)
                                    / (maxX - minX));
                    float y = pad + (h - pad * 2)
                            * (float) (1 - (num(p.get("ص")) - minY)
                                    / (maxY - minY));
                    canvas.drawCircle(x, y, dp(getContext(), 5),
                            paint(Color.argb(190, Color.red(accent),
                                    Color.green(accent),
                                    Color.blue(accent)), 0, true));
                }
            } else if (kind.equals("رسم_شموع")) {
                List<Map<String, Object>> candles =
                        (List<Map<String, Object>>) m.get("value");
                double lo = Double.MAX_VALUE, hi = -Double.MAX_VALUE;
                for (Map<String, Object> c : candles) {
                    lo = Math.min(lo, num(c.get("أدنى")));
                    hi = Math.max(hi, num(c.get("أعلى")));
                }
                if (hi == lo) { hi += 1; lo -= 1; }
                final double flo = lo, fhi = hi;
                float slot = (w - pad * 2) / candles.size();
                float bodyW = Math.max(dp(getContext(), 4), slot * 0.55f);
                int up = 0xFF4E8A74, down = 0xFFB3543F;
                for (int i = 0; i < candles.size(); i++) {
                    Map<String, Object> c = candles.get(i);
                    float cx = pad + slot * i + slot / 2;
                    java.util.function.DoubleFunction<Float> yOf = v ->
                            pad + (h - pad * 2)
                                    * (float) (1 - (v - flo) / (fhi - flo));
                    boolean rising = num(c.get("إغلاق"))
                            >= num(c.get("فتح"));
                    int color = rising ? up : down;
                    canvas.drawLine(cx, yOf.apply(num(c.get("أعلى"))),
                            cx, yOf.apply(num(c.get("أدنى"))),
                            paint(color, dp(getContext(), 1.5f), false));
                    float top = yOf.apply(Math.max(num(c.get("فتح")),
                            num(c.get("إغلاق"))));
                    float bottom = yOf.apply(Math.min(num(c.get("فتح")),
                            num(c.get("إغلاق"))));
                    if (bottom - top < dp(getContext(), 2))
                        bottom = top + dp(getContext(), 2);
                    canvas.drawRoundRect(new RectF(cx - bodyW / 2, top,
                            cx + bodyW / 2, bottom),
                            dp(getContext(), 2), dp(getContext(), 2),
                            paint(color, 0, true));
                }
            }
        }
    }
    private static Object chartCard(ViewGroup parent,
                                    Map<String, Object> m) {
        LinearLayout box = card(parent);
        box.setTag(m);
        ChartView view = new ChartView(parent.getContext(), m);
        box.addView(view);
        m.put("__redraw", (Runnable) view::invalidate);
        return box;
    }
    public static Object radarChart(ViewGroup parent, Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 3, "رسم_رادار");
        List<Object> vals = nums(a[0], 3, 8,
                "رسم_رادار بياخد من 3 لـ8 قيم: رسم_رادار([80، 60، 90])");
        List<Object> labs = labelsOf(a.length > 1 ? a[1] : null,
                vals.size(), "رسم_رادار");
        double top = a.length > 2 ? num(a[2])
                : vals.stream().mapToDouble(SahlWave40::num).max()
                        .orElse(100);
        if (top <= 0) top = 100;
        List<Object> clamped = new ArrayList<>();
        for (Object v : vals) clamped.add(clamp(v, 0, top));
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("__ui40", "رسم_رادار");
        m.put("value", clamped);
        m.put("labels", labs);
        m.put("max", norm(top));
        m.put("__cb", cb[0]);
        return chartCard(parent, m);
    }
    public static Object scatterChart(ViewGroup parent, Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "رسم_تشتت");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("__ui40", "رسم_تشتت");
        m.put("value", validateScatter(a[0]));
        m.put("__cb", cb[0]);
        return chartCard(parent, m);
    }
    public static Object candlestickChart(ViewGroup parent,
                                          Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "رسم_شموع");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("__ui40", "رسم_شموع");
        m.put("value", validateCandles(a[0]));
        m.put("__cb", cb[0]);
        return chartCard(parent, m);
    }
    public static Object areaChart(ViewGroup parent, Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "رسم_منطقة");
        List<Object> vals = nums(a[0], 2, 60,
                "رسم_منطقة بياخد من قيمتين لـ60 قيمة");
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("__ui40", "رسم_منطقة");
        m.put("value", vals);
        m.put("labels", labelsOf(a.length > 1 ? a[1] : null,
                vals.size(), "رسم_منطقة"));
        m.put("__cb", cb[0]);
        return chartCard(parent, m);
    }
    @SuppressWarnings("unchecked")
    private static Object chartValue(Object view, String kind,
                                     String name) {
        Map<String, Object> m = handle(view, kind, name);
        List<Object> out = new ArrayList<>();
        for (Object v : (List<Object>) m.get("value"))
            out.add(v instanceof Map
                    ? new LinkedHashMap<>((Map<?, ?>) v) : v);
        return out;
    }
    public static Object radarValue(Object v) {
        return chartValue(v, "رسم_رادار", "قيمة_رادار");
    }
    public static Object scatterValue(Object v) {
        // قيمة التشتت في المفسر قائمة [س، ص] — نفس الشكل هنا
        Map<String, Object> m = handle(v, "رسم_تشتت", "قيمة_تشتت");
        List<Object> out = new ArrayList<>();
        for (Object p : (List<Object>) m.get("value")) {
            Map<?, ?> pt = (Map<?, ?>) p;
            out.add(new ArrayList<>(Arrays.asList(
                    pt.get("س"), pt.get("ص"))));
        }
        return out;
    }
    public static Object candlesValue(Object v) {
        return chartValue(v, "رسم_شموع", "قيمة_شموع");
    }
    public static Object areaValue(Object v) {
        return chartValue(v, "رسم_منطقة", "قيمة_منطقة");
    }
    public static Object updateRadar(Object view, Object values) {
        Map<String, Object> m = handle(view, "رسم_رادار", "حدث_رادار");
        List<Object> vals = nums(values, 3, 8,
                "رسم_رادار بياخد من 3 لـ8 قيم: رسم_رادار([80، 60، 90])");
        if (vals.size() != ((List<?>) m.get("value")).size())
            throw new RuntimeException(
                    "حدث_رادار عدد القيم لازم يفضل زي الإنشاء");
        List<Object> clamped = new ArrayList<>();
        for (Object v : vals) clamped.add(clamp(v, 0, num(m.get("max"))));
        m.put("value", clamped);
        redraw(m);
        fire(m, clamped);
        return clamped;
    }
    public static Object updateScatter(Object view, Object points) {
        Map<String, Object> m = handle(view, "رسم_تشتت", "حدث_تشتت");
        List<Map<String, Object>> pts = validateScatter(points);
        m.put("value", pts);
        redraw(m);
        Object value = scatterValue(view);
        fire(m, value);
        return value;
    }
    public static Object updateCandles(Object view, Object candles) {
        Map<String, Object> m = handle(view, "رسم_شموع", "حدث_شموع");
        List<Map<String, Object>> vals = validateCandles(candles);
        m.put("value", vals);
        redraw(m);
        fire(m, vals);
        return vals;
    }
    public static Object updateArea(Object view, Object values) {
        Map<String, Object> m = handle(view, "رسم_منطقة", "حدث_منطقة");
        List<Object> vals = nums(values, 2, 60,
                "رسم_منطقة بياخد من قيمتين لـ60 قيمة");
        m.put("value", vals);
        redraw(m);
        fire(m, vals);
        return vals;
    }

    // ---------------- عرض تقويم ----------------
    private static final String[] MONTHS = {"يناير", "فبراير", "مارس",
            "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر",
            "أكتوبر", "نوفمبر", "ديسمبر"};
    private static final String[] WEEKDAYS = {"اثنين", "ثلاثاء",
            "أربعاء", "خميس", "جمعة", "سبت", "أحد"};
    public static Object calendarView(ViewGroup parent, Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 2, 3, "عرض_تقويم");
        int year = (int) num(a[0]), month = (int) num(a[1]);
        if (month < 1 || month > 12)
            throw new RuntimeException("عرض_تقويم الشهر من 1 لـ12");
        Set<Integer> marked = new HashSet<>();
        if (a.length > 2 && a[2] instanceof List) {
            for (Object item : (List<?>) a[2]) {
                if (item instanceof String
                        && text(item).contains("-")) {
                    String[] parts = text(item).split("-");
                    if (parts.length == 3
                            && (int) num(parts[0]) == year
                            && (int) num(parts[1]) == month)
                        marked.add((int) num(parts[2]));
                } else {
                    marked.add((int) num(item));
                }
            }
        }
        int dim = ((Number) daysInMonth(year, month)).intValue();
        marked.removeIf(d -> d < 1 || d > dim);
        Context c = parent.getContext();
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        m.put("__ui40", "عرض_تقويم");
        m.put("year", (long) year);
        m.put("month", (long) month);
        m.put("marked", marked);
        m.put("value", "");
        m.put("__cb", cb[0]);
        LinearLayout head = row(c);
        TextView prev = pill(c, "السابق", false);
        TextView title = label(c, "", 16, SahlUI.TEXT, true);
        title.setGravity(Gravity.CENTER);
        TextView next = pill(c, "التالي", false);
        head.addView(prev);
        head.addView(title, weight());
        head.addView(next);
        box.addView(head);
        LinearLayout grid = new LinearLayout(c);
        grid.setOrientation(LinearLayout.VERTICAL);
        box.addView(grid);
        Runnable rebuild = () -> {
            int y = ((Number) m.get("year")).intValue();
            int mo = ((Number) m.get("month")).intValue();
            title.setText(MONTHS[mo - 1] + " " + y);
            grid.removeAllViews();
            LinearLayout weekHead = row(c);
            for (String d : WEEKDAYS) {
                TextView t = label(c, d, 11.5f, SahlUI.TEXT_DIM, true);
                t.setGravity(Gravity.CENTER);
                weekHead.addView(t, weight());
            }
            grid.addView(weekHead);
            int first = ((Number) firstWeekday(y, mo)).intValue();
            int days = ((Number) daysInMonth(y, mo)).intValue();
            LinearLayout week = null;
            for (int cell = 0; cell < first + days; cell++) {
                if (cell % 7 == 0) {
                    week = row(c);
                    grid.addView(week);
                }
                if (cell < first) {
                    week.addView(new View(c), weight());
                    continue;
                }
                int day = cell - first + 1;
                String date = String.format(java.util.Locale.US,
                        "%d-%02d-%02d", y, mo, day);
                boolean selected = date.equals(m.get("value"));
                TextView cellView = label(c, String.valueOf(day), 14,
                        selected ? SahlUI.ON_ACCENT : SahlUI.TEXT,
                        selected || marked.contains(day));
                cellView.setGravity(Gravity.CENTER);
                cellView.setMinHeight(dp(c, 48));
                cellView.setContentDescription(date
                        + (marked.contains(day) ? "، يوم معلّم" : ""));
                GradientDrawable g = SahlUI.rounded(
                        selected ? SahlUI.ACCENT
                                : marked.contains(day)
                                        ? SahlUI.ACCENT_SOFT
                                        : Color.TRANSPARENT,
                        999, c);
                cellView.setBackground(new RippleDrawable(
                        android.content.res.ColorStateList
                                .valueOf(0x22000000), g, null));
                cellView.setOnClickListener(v ->
                        selectCalendarDay(box, day));
                LinearLayout.LayoutParams lp = weight();
                lp.setMargins(dp(c, 2), dp(c, 2), dp(c, 2), dp(c, 2));
                week.addView(cellView, lp);
            }
            if (week != null) {
                int cells = week.getChildCount();
                for (int i = cells; i < 7; i++)
                    week.addView(new View(c), weight());
            }
        };
        m.put("__redraw", rebuild);
        prev.setOnClickListener(v -> prevCalendarMonth(box));
        next.setOnClickListener(v -> nextCalendarMonth(box));
        rebuild.run();
        return box;
    }
    public static Object calendarValue(Object view) {
        return handle(view, "عرض_تقويم", "قيمة_تقويم").get("value");
    }
    public static Object calendarMonth(Object view) {
        Map<String, Object> m = handle(view, "عرض_تقويم", "شهر_تقويم");
        return String.format(java.util.Locale.US, "%d-%02d",
                ((Number) m.get("year")).intValue(),
                ((Number) m.get("month")).intValue());
    }
    public static Object selectCalendarDay(Object view, Object dayObj) {
        Map<String, Object> m = handle(view, "عرض_تقويم",
                "عين_يوم_تقويم");
        int y = ((Number) m.get("year")).intValue();
        int mo = ((Number) m.get("month")).intValue();
        int day = (int) num(dayObj);
        if (day < 1 || day > ((Number) daysInMonth(y, mo)).intValue())
            throw new RuntimeException("يوم " + day + " مش في شهر "
                    + calendarMonth(view));
        String date = String.format(java.util.Locale.US,
                "%d-%02d-%02d", y, mo, day);
        setValue(m, "value", date);
        return date;
    }
    private static Object calendarStep(Object view, int delta,
                                       String name) {
        Map<String, Object> m = handle(view, "عرض_تقويم", name);
        long total = ((Number) m.get("year")).longValue() * 12
                + (((Number) m.get("month")).longValue() - 1) + delta;
        m.put("year", total / 12);
        m.put("month", total % 12 + 1);
        redraw(m);
        return calendarMonth(view);
    }
    public static Object nextCalendarMonth(Object view) {
        return calendarStep(view, 1, "شهر_التالي_تقويم");
    }
    public static Object prevCalendarMonth(Object view) {
        return calendarStep(view, -1, "شهر_السابق_تقويم");
    }

    // ---------------- لوحة كانبان ----------------
    public static Object kanbanBoard(ViewGroup parent, Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "لوحة_كانبان");
        List<Map<String, Object>> cols = validateKanban(a[0]);
        Context c = parent.getContext();
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        m.put("__ui40", "لوحة_كانبان");
        m.put("columns", cols);
        m.put("__cb", cb[0]);
        HorizontalScrollView scroll = new HorizontalScrollView(c);
        scroll.setHorizontalScrollBarEnabled(false);
        LinearLayout strip = row(c);
        strip.setGravity(Gravity.TOP);
        scroll.addView(strip);
        box.addView(scroll);
        Runnable rebuild = () -> {
            strip.removeAllViews();
            for (int ci = 0; ci < cols.size(); ci++) {
                Map<String, Object> col = cols.get(ci);
                LinearLayout column = new LinearLayout(c);
                column.setOrientation(LinearLayout.VERTICAL);
                column.setPadding(dp(c, 10), dp(c, 10), dp(c, 10),
                        dp(c, 10));
                column.setBackground(bg(c, SahlUI.SURFACE_HIGH,
                        SahlUI.RADIUS));
                LinearLayout.LayoutParams clp =
                        new LinearLayout.LayoutParams(dp(c, 168),
                                ViewGroup.LayoutParams.WRAP_CONTENT);
                clp.setMargins(0, 0, dp(c, 10), 0);
                List<?> cards = (List<?>) col.get("بطاقات");
                column.addView(label(c, text(col.get("عنوان"))
                        + " (" + cards.size() + ")", 14.5f,
                        SahlUI.TEXT, true));
                for (Object cardObj : cards) {
                    String cardName = text(cardObj);
                    LinearLayout cardView = new LinearLayout(c);
                    cardView.setOrientation(LinearLayout.VERTICAL);
                    cardView.setPadding(dp(c, 10), dp(c, 8), dp(c, 10),
                            dp(c, 8));
                    cardView.setBackground(bg(c, SahlUI.SURFACE,
                            SahlUI.RADIUS_SM));
                    LinearLayout.LayoutParams klp =
                            new LinearLayout.LayoutParams(
                                    ViewGroup.LayoutParams.MATCH_PARENT,
                                    ViewGroup.LayoutParams.WRAP_CONTENT);
                    klp.setMargins(0, dp(c, 8), 0, 0);
                    cardView.addView(label(c, cardName, 13.5f,
                            SahlUI.TEXT, false));
                    if (cols.size() > 1) {
                        int nextCol = (ci + 1) % cols.size();
                        TextView move = pill(c, "انقل إلى "
                                + text(cols.get(nextCol).get("عنوان")),
                                false);
                        move.setTextSize(12 * SahlUI.FONT_SCALE);
                        move.setOnClickListener(v -> moveKanbanCard(
                                box, cardName,
                                text(cols.get(nextCol).get("عنوان"))));
                        LinearLayout.LayoutParams mlp =
                                new LinearLayout.LayoutParams(
                                        ViewGroup.LayoutParams
                                                .MATCH_PARENT,
                                        ViewGroup.LayoutParams
                                                .WRAP_CONTENT);
                        mlp.setMargins(0, dp(c, 6), 0, 0);
                        cardView.addView(move, mlp);
                    }
                    column.addView(cardView, klp);
                }
                strip.addView(column, clp);
            }
        };
        m.put("__redraw", rebuild);
        rebuild.run();
        return box;
    }
    @SuppressWarnings("unchecked")
    public static Object kanbanValue(Object view) {
        Map<String, Object> m = handle(view, "لوحة_كانبان",
                "قيمة_كانبان");
        Map<String, Object> out = new LinkedHashMap<>();
        for (Map<String, Object> col
                : (List<Map<String, Object>>) m.get("columns"))
            out.put(text(col.get("عنوان")),
                    new ArrayList<>((List<?>) col.get("بطاقات")));
        return out;
    }
    @SuppressWarnings("unchecked")
    public static Object moveKanbanCard(Object view, Object cardObj,
                                        Object columnObj) {
        Map<String, Object> m = handle(view, "لوحة_كانبان",
                "انقل_بطاقة_كانبان");
        List<Map<String, Object>> cols =
                (List<Map<String, Object>>) m.get("columns");
        String cardName = text(cardObj);
        int target = indexOf(cols, columnObj, "عمود كانبان", "عنوان");
        int source = -1;
        for (int i = 0; i < cols.size(); i++)
            if (((List<?>) cols.get(i).get("بطاقات"))
                    .contains(cardName))
                source = i;
        if (source < 0)
            throw new RuntimeException(
                    "بطاقة كانبان مش موجودة «" + cardName + "»");
        String title = text(cols.get(target).get("عنوان"));
        if (source == target) return title;
        ((List<Object>) cols.get(source).get("بطاقات")).remove(cardName);
        ((List<Object>) cols.get(target).get("بطاقات")).add(cardName);
        redraw(m);
        Map<String, Object> event = new LinkedHashMap<>();
        event.put("بطاقة", cardName);
        event.put("عمود", title);
        fire(m, event);
        return title;
    }

    // ---------------- متصفح ملفات ----------------
    @SuppressWarnings("unchecked")
    private static List<Map<String, Object>> currentEntries(
            Map<String, Object> m) {
        List<Map<String, Object>> entries =
                (List<Map<String, Object>>) m.get("root");
        for (Object name : (List<Object>) m.get("path")) {
            for (Map<String, Object> e : entries)
                if (text(e.get("اسم")).equals(text(name)))
                    entries = (List<Map<String, Object>>)
                            e.get("أبناء");
        }
        return entries;
    }
    @SuppressWarnings("unchecked")
    private static String filesPath(Map<String, Object> m) {
        List<Object> path = (List<Object>) m.get("path");
        if (path.isEmpty()) return "/";
        StringBuilder sb = new StringBuilder();
        for (Object name : path) sb.append("/").append(text(name));
        return sb.toString();
    }
    public static Object fileBrowser(ViewGroup parent, Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "متصفح_ملفات");
        List<Map<String, Object>> entries = validateFiles(a[0], 0);
        Context c = parent.getContext();
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        m.put("__ui40", "متصفح_ملفات");
        m.put("root", entries);
        m.put("path", new ArrayList<>());
        m.put("value", "");
        m.put("__cb", cb[0]);
        TextView pathLabel = label(c, "/", 13, SahlUI.TEXT_DIM, true);
        box.addView(pathLabel);
        LinearLayout list = new LinearLayout(c);
        list.setOrientation(LinearLayout.VERTICAL);
        box.addView(list);
        Runnable rebuild = () -> {
            pathLabel.setText(filesPath(m));
            list.removeAllViews();
            if (!((List<?>) m.get("path")).isEmpty()) {
                LinearLayout back = row(c);
                back.setMinimumHeight(dp(c, 48));
                back.addView(icon(c, "arrow_back", 22, SahlUI.ACCENT));
                TextView t = label(c, "  رجوع", 14, SahlUI.TEXT, true);
                back.addView(t, weight());
                back.setContentDescription("رجوع للمجلد السابق");
                back.setOnClickListener(v -> fileBrowserBack(box));
                list.addView(back);
            }
            for (Map<String, Object> e : currentEntries(m)) {
                boolean folder = "مجلد".equals(e.get("نوع"));
                LinearLayout itemRow = row(c);
                itemRow.setMinimumHeight(dp(c, 52));
                itemRow.setPadding(dp(c, 6), dp(c, 4), dp(c, 6),
                        dp(c, 4));
                itemRow.addView(icon(c, folder ? "folder_open" : "code",
                        24, folder ? SahlUI.ACCENT : SahlUI.TEXT_DIM));
                LinearLayout texts = new LinearLayout(c);
                texts.setOrientation(LinearLayout.VERTICAL);
                texts.setPadding(dp(c, 10), 0, dp(c, 10), 0);
                texts.addView(label(c, text(e.get("اسم")), 14.5f,
                        SahlUI.TEXT, false));
                texts.addView(label(c, folder ? "مجلد"
                        : text(formatSize(e.get("حجم"))), 12,
                        SahlUI.TEXT_DIM, false));
                itemRow.addView(texts, weight());
                if (folder)
                    itemRow.addView(icon(c, "chevron_left", 22,
                            SahlUI.TEXT_DIM));
                itemRow.setContentDescription(text(e.get("اسم")));
                itemRow.setOnClickListener(v ->
                        openFileItem(box, text(e.get("اسم"))));
                list.addView(itemRow);
            }
        };
        m.put("__redraw", rebuild);
        rebuild.run();
        return box;
    }
    public static Object fileBrowserValue(Object view) {
        return handle(view, "متصفح_ملفات", "قيمة_ملفات").get("value");
    }
    public static Object fileBrowserPath(Object view) {
        return filesPath(handle(view, "متصفح_ملفات", "مسار_ملفات"));
    }
    public static Object fileBrowserItems(Object view) {
        Map<String, Object> m = handle(view, "متصفح_ملفات",
                "عناصر_ملفات");
        List<Object> out = new ArrayList<>();
        for (Map<String, Object> e : currentEntries(m))
            out.add(text(e.get("اسم")));
        return out;
    }
    @SuppressWarnings("unchecked")
    public static Object openFileItem(Object view, Object nameObj) {
        Map<String, Object> m = handle(view, "متصفح_ملفات",
                "اختر_عنصر_ملفات");
        List<Map<String, Object>> entries = currentEntries(m);
        int idx = indexOf(entries, nameObj, "عنصر ملفات", "اسم");
        Map<String, Object> item = entries.get(idx);
        if ("مجلد".equals(item.get("نوع"))) {
            ((List<Object>) m.get("path")).add(text(item.get("اسم")));
            redraw(m);
            return filesPath(m);
        }
        String base = filesPath(m);
        String full = (base.equals("/") ? "" : base) + "/"
                + text(item.get("اسم"));
        m.put("value", full);
        fire(m, full);
        return full;
    }
    @SuppressWarnings("unchecked")
    public static Object fileBrowserBack(Object view) {
        Map<String, Object> m = handle(view, "متصفح_ملفات",
                "ارجع_مجلد_ملفات");
        List<Object> path = (List<Object>) m.get("path");
        if (!path.isEmpty()) path.remove(path.size() - 1);
        redraw(m);
        return filesPath(m);
    }

    // ---------------- تحكم وسائط ----------------
    private static String clock(long seconds) {
        long s = Math.max(0, seconds);
        return (s / 60) + ":" + String.format(
                java.util.Locale.US, "%02d", s % 60);
    }
    public static Object mediaControls(ViewGroup parent, Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 2, 2, "تحكم_وسائط");
        long duration = (long) num(a[1]);
        if (duration <= 0)
            throw new RuntimeException(
                    "تحكم_وسائط المدة بالثواني لازم تكون موجبة");
        Context c = parent.getContext();
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        m.put("__ui40", "تحكم_وسائط");
        m.put("title", text(a[0]));
        m.put("duration", duration);
        m.put("value", 0L);
        m.put("state", "موقوف");
        m.put("__cb", cb[0]);
        LinearLayout head = row(c);
        head.addView(icon(c, "volume_up", 26, SahlUI.ACCENT));
        TextView title = label(c, "  " + text(a[0]), 16,
                SahlUI.TEXT, true);
        head.addView(title, weight());
        box.addView(head);
        SeekBar seek = new SeekBar(c);
        seek.setMax((int) duration);
        seek.setContentDescription("موضع التشغيل");
        box.addView(seek);
        LinearLayout times = row(c);
        TextView posLabel = label(c, "0:00", 12.5f, SahlUI.TEXT_DIM,
                false);
        TextView durLabel = label(c, clock(duration), 12.5f,
                SahlUI.TEXT_DIM, false);
        times.addView(posLabel);
        times.addView(new View(c), weight());
        times.addView(durLabel);
        box.addView(times);
        LinearLayout controls = row(c);
        controls.setGravity(Gravity.CENTER);
        TextView prev = pill(c, "السابق", false);
        TextView toggle = pill(c, "تشغيل", true);
        TextView next = pill(c, "التالي", false);
        LinearLayout.LayoutParams cp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT,
                ViewGroup.LayoutParams.WRAP_CONTENT);
        cp.setMargins(dp(c, 6), dp(c, 8), dp(c, 6), 0);
        controls.addView(prev, cp);
        controls.addView(toggle, cp);
        controls.addView(next, cp);
        box.addView(controls);
        Handler handler = new Handler(Looper.getMainLooper());
        Runnable[] tick = new Runnable[1];
        tick[0] = () -> {
            if ("شغال".equals(m.get("state"))) {
                advanceMedia(box, 1L);
                if ("شغال".equals(m.get("state")))
                    handler.postDelayed(tick[0], 1000);
            }
        };
        m.put("__handler", handler);
        m.put("__tick", tick[0]);
        Runnable rebuild = () -> {
            long pos = ((Number) m.get("value")).longValue();
            seek.setProgress((int) pos);
            posLabel.setText(clock(pos));
            toggle.setText("شغال".equals(m.get("state"))
                    ? "إيقاف" : "تشغيل");
        };
        m.put("__redraw", rebuild);
        seek.setOnSeekBarChangeListener(
                new SeekBar.OnSeekBarChangeListener() {
            @Override public void onProgressChanged(SeekBar s,
                    int progress, boolean fromUser) {
                if (fromUser) seekMedia(box, (long) progress);
            }
            @Override public void onStartTrackingTouch(SeekBar s) {}
            @Override public void onStopTrackingTouch(SeekBar s) {}
        });
        prev.setOnClickListener(v -> prevMedia(box));
        next.setOnClickListener(v -> nextMedia(box));
        toggle.setOnClickListener(v -> toggleMedia(box));
        box.addOnAttachStateChangeListener(
                new View.OnAttachStateChangeListener() {
            @Override public void onViewAttachedToWindow(View v) {}
            @Override public void onViewDetachedFromWindow(View v) {
                handler.removeCallbacks(tick[0]);
            }
        });
        rebuild.run();
        return box;
    }
    public static Object mediaPosition(Object view) {
        return handle(view, "تحكم_وسائط", "قيمة_وسائط").get("value");
    }
    public static Object mediaState(Object view) {
        return handle(view, "تحكم_وسائط", "حالة_وسائط").get("state");
    }
    private static Object mediaSetState(Map<String, Object> m,
                                        String state) {
        if (!state.equals(m.get("state"))) {
            m.put("state", state);
            Handler handler = (Handler) m.get("__handler");
            Runnable tick = (Runnable) m.get("__tick");
            if (handler != null && tick != null) {
                handler.removeCallbacks(tick);
                if (state.equals("شغال"))
                    handler.postDelayed(tick, 1000);
            }
            redraw(m);
            fire(m, state);
        }
        return state;
    }
    public static Object playMedia(Object view) {
        Map<String, Object> m = handle(view, "تحكم_وسائط", "شغل_وسائط");
        if ("خلص".equals(m.get("state"))) m.put("value", 0L);
        return mediaSetState(m, "شغال");
    }
    public static Object pauseMedia(Object view) {
        Map<String, Object> m = handle(view, "تحكم_وسائط", "اوقف_وسائط");
        if ("شغال".equals(m.get("state")))
            return mediaSetState(m, "موقوف");
        return m.get("state");
    }
    public static Object toggleMedia(Object view) {
        Map<String, Object> m = handle(view, "تحكم_وسائط", "بدل_وسائط");
        return "شغال".equals(m.get("state"))
                ? pauseMedia(view) : playMedia(view);
    }
    private static Object mediaSkip(Object view, String event,
                                    String name) {
        Map<String, Object> m = handle(view, "تحكم_وسائط", name);
        m.put("value", 0L);
        if ("خلص".equals(m.get("state"))) m.put("state", "موقوف");
        redraw(m);
        fire(m, event);
        return event;
    }
    public static Object nextMedia(Object view) {
        return mediaSkip(view, "التالي", "التالي_وسائط");
    }
    public static Object prevMedia(Object view) {
        return mediaSkip(view, "السابق", "السابق_وسائط");
    }
    public static Object seekMedia(Object view, Object seconds) {
        Map<String, Object> m = handle(view, "تحكم_وسائط",
                "عين_موضع_وسائط");
        long duration = ((Number) m.get("duration")).longValue();
        long pos = ((Number) clamp(seconds, 0, duration)).longValue();
        m.put("value", pos);
        if (pos < duration && "خلص".equals(m.get("state")))
            m.put("state", "موقوف");
        redraw(m);
        return pos;
    }
    public static Object advanceMedia(Object view, Object seconds) {
        Map<String, Object> m = handle(view, "تحكم_وسائط",
                "تقدم_وسائط");
        if ("شغال".equals(m.get("state"))) {
            long duration = ((Number) m.get("duration")).longValue();
            long pos = Math.min(duration,
                    ((Number) m.get("value")).longValue()
                            + Math.max(0, (long) num(seconds)));
            m.put("value", pos);
            if (pos >= duration && !"خلص".equals(m.get("state"))) {
                m.put("state", "خلص");
                Handler handler = (Handler) m.get("__handler");
                Runnable tick = (Runnable) m.get("__tick");
                if (handler != null && tick != null)
                    handler.removeCallbacks(tick);
                redraw(m);
                fire(m, "خلص");
                return pos;
            }
            redraw(m);
        }
        return m.get("value");
    }

    // ---------------- موجة صوتية ----------------
    private static final class WaveformView extends View {
        final Map<String, Object> m;
        WaveformView(Context c, Map<String, Object> m) {
            super(c);
            this.m = m;
            setContentDescription("موجة صوتية، اسحب للتقدم");
        }
        @Override protected void onMeasure(int w, int h) {
            setMeasuredDimension(MeasureSpec.getSize(w),
                    dp(getContext(), 72));
        }
        @SuppressWarnings("unchecked")
        @Override protected void onDraw(Canvas canvas) {
            super.onDraw(canvas);
            List<Object> peaks = (List<Object>) m.get("peaks");
            double progress = num(m.get("value"));
            float w = getWidth(), h = getHeight();
            float slot = w / peaks.size();
            float barW = Math.max(dp(getContext(), 2), slot * 0.55f);
            Paint played = new Paint(Paint.ANTI_ALIAS_FLAG);
            played.setColor(SahlUI.ACCENT);
            Paint rest = new Paint(Paint.ANTI_ALIAS_FLAG);
            rest.setColor(SahlUI.OUTLINE);
            for (int i = 0; i < peaks.size(); i++) {
                float cx = slot * i + slot / 2;
                float barH = Math.max(dp(getContext(), 4),
                        (float) num(peaks.get(i)) * (h - dp(getContext(), 8)));
                boolean done = (i + 0.5) / peaks.size() <= progress;
                canvas.drawRoundRect(new RectF(cx - barW / 2,
                        (h - barH) / 2, cx + barW / 2, (h + barH) / 2),
                        barW / 2, barW / 2, done ? played : rest);
            }
        }
        @Override public boolean onTouchEvent(MotionEvent e) {
            if (e.getAction() == MotionEvent.ACTION_DOWN
                    || e.getAction() == MotionEvent.ACTION_MOVE) {
                double t = getWidth() == 0 ? 0
                        : Math.max(0, Math.min(1,
                                e.getX() / (double) getWidth()));
                // الاتجاه من اليمين في الواجهة العربية
                if (getLayoutDirection() == LAYOUT_DIRECTION_RTL)
                    t = 1 - t;
                setWaveform(getTag(), t);
                return true;
            }
            return super.onTouchEvent(e);
        }
    }
    public static Object audioWaveform(ViewGroup parent,
                                       Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "موجة_صوتية");
        List<Object> peaks = nums(a[0], 8, 64,
                "موجة_صوتية بتاخد من 8 لـ64 قمة بين 0 و1");
        List<Object> clamped = new ArrayList<>();
        for (Object p : peaks) clamped.add(clamp(p, 0, 1));
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        m.put("__ui40", "موجة_صوتية");
        m.put("peaks", clamped);
        m.put("value", a.length > 1 ? clamp(a[1], 0, 1) : 0L);
        m.put("__cb", cb[0]);
        WaveformView view = new WaveformView(parent.getContext(), m);
        view.setTag(box);
        box.addView(view);
        m.put("__redraw", (Runnable) view::invalidate);
        return box;
    }
    public static Object waveformValue(Object view) {
        return handle(view, "موجة_صوتية", "قيمة_موجة").get("value");
    }
    public static Object setWaveform(Object view, Object progress) {
        Map<String, Object> m = handle(view, "موجة_صوتية",
                "عين_تقدم_موجة");
        Object value = clamp(progress, 0, 1);
        setValue(m, "value", value);
        return value;
    }

    // ---------------- جدول بيانات ----------------
    public static Object dataTable(ViewGroup parent, Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 2, 2, "جدول_بيانات");
        if (!(a[0] instanceof List)
                || ((List<?>) a[0]).isEmpty()
                || ((List<?>) a[0]).size() > 6)
            throw new RuntimeException(
                    "جدول_بيانات بياخد من عمود لـ6 أعمدة: "
                    + "جدول_بيانات([\"الاسم\"، \"النقاط\"]، [[\"سارة\"، 90]])");
        List<Object> cols = new ArrayList<>();
        Set<String> seen = new HashSet<>();
        for (Object col : (List<?>) a[0]) {
            String title = text(col);
            if (title.isEmpty() || !seen.add(title))
                throw new RuntimeException(
                        "أعمدة جدول بيانات فاضية أو مكررة");
            cols.add(title);
        }
        if (!(a[1] instanceof List) || ((List<?>) a[1]).size() > 200)
            throw new RuntimeException(
                    "جدول_بيانات الصفوف قائمة لحد 200 صف");
        List<Object> rows = new ArrayList<>();
        for (Object rowObj : (List<?>) a[1]) {
            if (!(rowObj instanceof List)
                    || ((List<?>) rowObj).size() != cols.size())
                throw new RuntimeException(
                        "كل صف في جدول_بيانات لازم يكون بعدد الأعمدة نفسه");
            rows.add(new ArrayList<>((List<?>) rowObj));
        }
        Context c = parent.getContext();
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        m.put("__ui40", "جدول_بيانات");
        m.put("columns", cols);
        m.put("rows", rows);
        m.put("sort_col", -1L);
        m.put("sort_desc", false);
        m.put("__cb", cb[0]);
        LinearLayout table = new LinearLayout(c);
        table.setOrientation(LinearLayout.VERTICAL);
        box.addView(table);
        Runnable rebuild = () -> {
            table.removeAllViews();
            LinearLayout head = row(c);
            head.setBackground(bg(c, SahlUI.SURFACE_HIGH,
                    SahlUI.RADIUS_SM));
            for (int i = 0; i < cols.size(); i++) {
                int idx = i;
                String suffix = ((Number) m.get("sort_col")).intValue()
                        == i
                        ? (Boolean.TRUE.equals(m.get("sort_desc"))
                                ? " ↓" : " ↑") : "";
                TextView t = label(c, text(cols.get(i)) + suffix, 13.5f,
                        SahlUI.TEXT, true);
                t.setGravity(Gravity.CENTER);
                t.setMinHeight(dp(c, 48));
                t.setContentDescription("رتب حسب " + text(cols.get(i)));
                t.setOnClickListener(v -> sortTable(box, (long) idx));
                head.addView(t, weight());
            }
            table.addView(head);
            List<?> currentRows = (List<?>) m.get("rows");
            for (int r = 0; r < currentRows.size(); r++) {
                int rowIdx = r;
                LinearLayout rowView = row(c);
                rowView.setMinimumHeight(dp(c, 48));
                if (r % 2 == 1)
                    rowView.setBackground(bg(c, SahlUI.SURFACE_HIGH,
                            SahlUI.RADIUS_SM));
                for (Object cell : (List<?>) currentRows.get(r)) {
                    TextView t = label(c, text(cell), 13.5f,
                            SahlUI.TEXT, false);
                    t.setGravity(Gravity.CENTER);
                    rowView.addView(t, weight());
                }
                rowView.setOnClickListener(v ->
                        pressTableRow(box, (long) rowIdx));
                table.addView(rowView);
            }
        };
        m.put("__redraw", rebuild);
        rebuild.run();
        return box;
    }
    @SuppressWarnings("unchecked")
    public static Object tableValue(Object view) {
        Map<String, Object> m = handle(view, "جدول_بيانات",
                "قيمة_جدول");
        List<Object> out = new ArrayList<>();
        for (Object row : (List<Object>) m.get("rows"))
            out.add(new ArrayList<>((List<?>) row));
        return out;
    }
    private static boolean isNumericCell(Object cell) {
        if (cell instanceof Boolean) return false;
        if (cell instanceof Number) return true;
        try {
            Double.parseDouble(text(cell).trim());
            return true;
        } catch (Exception e) {
            return false;
        }
    }
    @SuppressWarnings("unchecked")
    public static Object sortTable(Object view, Object columnObj) {
        Map<String, Object> m = handle(view, "جدول_بيانات", "رتب_جدول");
        List<Object> cols = (List<Object>) m.get("columns");
        List<Map<String, Object>> colMaps = new ArrayList<>();
        for (Object col : cols) {
            Map<String, Object> cm = new LinkedHashMap<>();
            cm.put("عنوان", col);
            colMaps.add(cm);
        }
        int idx = indexOf(colMaps, columnObj, "عمود جدول", "عنوان");
        boolean desc = ((Number) m.get("sort_col")).intValue() == idx
                && !Boolean.TRUE.equals(m.get("sort_desc"));
        m.put("sort_col", (long) idx);
        m.put("sort_desc", desc);
        List<Object> numeric = new ArrayList<>(), textual =
                new ArrayList<>();
        for (Object row : (List<Object>) m.get("rows"))
            (isNumericCell(((List<?>) row).get(idx))
                    ? numeric : textual).add(row);
        Comparator<Object> byNum = Comparator.comparingDouble(
                row -> num(((List<?>) row).get(idx)));
        Comparator<Object> byText = Comparator.comparing(
                row -> text(((List<?>) row).get(idx)).trim());
        numeric.sort(desc ? byNum.reversed() : byNum);
        textual.sort(desc ? byText.reversed() : byText);
        List<Object> sorted = new ArrayList<>();
        if (desc) { sorted.addAll(textual); sorted.addAll(numeric); }
        else { sorted.addAll(numeric); sorted.addAll(textual); }
        m.put("rows", sorted);
        redraw(m);
        fire(m, cols.get(idx));
        return tableValue(view);
    }
    public static Object tableSortState(Object view) {
        Map<String, Object> m = handle(view, "جدول_بيانات",
                "ترتيب_جدول");
        int idx = ((Number) m.get("sort_col")).intValue();
        if (idx < 0) return "";
        return text(((List<?>) m.get("columns")).get(idx)) + ":"
                + (Boolean.TRUE.equals(m.get("sort_desc"))
                        ? "تنازلي" : "تصاعدي");
    }
    public static Object pressTableRow(Object view, Object indexObj) {
        Map<String, Object> m = handle(view, "جدول_بيانات",
                "اضغط_صف_جدول");
        List<?> rows = (List<?>) m.get("rows");
        if (rows.isEmpty())
            throw new RuntimeException(
                    "جدول_بيانات فاضي، مفيش صف للضغط");
        int idx = Math.max(0, Math.min(rows.size() - 1,
                (int) num(indexObj)));
        List<Object> row = new ArrayList<>((List<?>) rows.get(idx));
        fire(m, row);
        return row;
    }

    // ---------------- شجرة عناصر ----------------
    @SuppressWarnings("unchecked")
    private static void collectTitles(
            List<Map<String, Object>> nodes, List<String> out) {
        for (Map<String, Object> n : nodes) {
            out.add(text(n.get("عنوان")));
            collectTitles((List<Map<String, Object>>) n.get("أبناء"),
                    out);
        }
    }
    @SuppressWarnings("unchecked")
    private static String treeTitle(Map<String, Object> m,
                                    Object titleObj) {
        List<String> titles = new ArrayList<>();
        collectTitles((List<Map<String, Object>>) m.get("nodes"),
                titles);
        String title = text(titleObj);
        if (!titles.contains(title))
            throw new RuntimeException(
                    "عقدة شجرة مش موجودة «" + title + "»");
        return title;
    }
    public static Object treeView(ViewGroup parent, Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 1, "شجرة_عناصر");
        List<Map<String, Object>> nodes = validateTree(a[0], 0,
                new HashSet<>());
        Context c = parent.getContext();
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        m.put("__ui40", "شجرة_عناصر");
        m.put("nodes", nodes);
        m.put("expanded", new HashSet<String>());
        m.put("__cb", cb[0]);
        LinearLayout list = new LinearLayout(c);
        list.setOrientation(LinearLayout.VERTICAL);
        box.addView(list);
        Runnable rebuild = () -> {
            list.removeAllViews();
            addTreeRows(c, box, m, nodes, 0, list);
        };
        m.put("__redraw", rebuild);
        rebuild.run();
        return box;
    }
    @SuppressWarnings("unchecked")
    private static void addTreeRows(Context c, View root,
            Map<String, Object> m,
            List<Map<String, Object>> nodes, int depth,
            LinearLayout list) {
        Set<String> expanded = (Set<String>) m.get("expanded");
        for (Map<String, Object> node : nodes) {
            String title = text(node.get("عنوان"));
            List<Map<String, Object>> children =
                    (List<Map<String, Object>>) node.get("أبناء");
            LinearLayout rowView = row(c);
            rowView.setMinimumHeight(dp(c, 48));
            rowView.setPadding(dp(c, 8 + depth * 22), dp(c, 4),
                    dp(c, 8), dp(c, 4));
            if (!children.isEmpty()) {
                View chevron = icon(c, "expand_more", 22,
                        SahlUI.ACCENT);
                chevron.setRotation(expanded.contains(title) ? 0 : 90);
                rowView.addView(chevron);
            } else {
                View dot = icon(c, "check_circle", 16,
                        SahlUI.TEXT_DIM);
                rowView.addView(dot);
            }
            TextView t = label(c, "  " + title, 14.5f, SahlUI.TEXT,
                    !children.isEmpty());
            rowView.addView(t, weight());
            rowView.setContentDescription(title);
            rowView.setOnClickListener(v -> {
                if (children.isEmpty()) pressTreeNode(root, title);
                else toggleTreeNode(root, title);
            });
            list.addView(rowView);
            if (!children.isEmpty() && expanded.contains(title))
                addTreeRows(c, root, m, children, depth + 1, list);
        }
    }
    @SuppressWarnings("unchecked")
    public static Object treeValue(Object view) {
        Map<String, Object> m = handle(view, "شجرة_عناصر", "قيمة_شجرة");
        List<String> titles = new ArrayList<>();
        collectTitles((List<Map<String, Object>>) m.get("nodes"),
                titles);
        Set<String> expanded = (Set<String>) m.get("expanded");
        List<Object> out = new ArrayList<>();
        for (String t : titles)
            if (expanded.contains(t)) out.add(t);
        return out;
    }
    @SuppressWarnings("unchecked")
    private static Object treeSet(Object view, Object titleObj,
                                  String mode, String name) {
        Map<String, Object> m = handle(view, "شجرة_عناصر", name);
        String title = treeTitle(m, titleObj);
        Set<String> expanded = (Set<String>) m.get("expanded");
        if (mode.equals("toggle")) {
            if (!expanded.remove(title)) expanded.add(title);
        } else if (mode.equals("expand")) {
            expanded.add(title);
        } else {
            expanded.remove(title);
        }
        redraw(m);
        fire(m, title);
        return expanded.contains(title);
    }
    public static Object toggleTreeNode(Object v, Object t) {
        return treeSet(v, t, "toggle", "بدل_عقدة_شجرة");
    }
    public static Object expandTreeNode(Object v, Object t) {
        return treeSet(v, t, "expand", "وسع_عقدة_شجرة");
    }
    public static Object collapseTreeNode(Object v, Object t) {
        return treeSet(v, t, "collapse", "اطو_عقدة_شجرة");
    }
    public static Object pressTreeNode(Object view, Object titleObj) {
        Map<String, Object> m = handle(view, "شجرة_عناصر",
                "اضغط_عقدة_شجرة");
        String title = treeTitle(m, titleObj);
        fire(m, title);
        return title;
    }

    // ---------------- لوحة ألوان ----------------
    public static Object colorPalette(ViewGroup parent, Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "لوحة_ألوان");
        List<Object> colors = validatePalette(a[0]);
        String selected = text(colors.get(0));
        if (a.length > 1) {
            String wanted = text(a[1]).trim()
                    .toUpperCase(java.util.Locale.US);
            if (!colors.contains(wanted))
                throw new RuntimeException(
                        "لون مختار مش في اللوحة «" + wanted + "»");
            selected = wanted;
        }
        Context c = parent.getContext();
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        m.put("__ui40", "لوحة_ألوان");
        m.put("colors", colors);
        m.put("value", selected);
        m.put("__cb", cb[0]);
        LinearLayout grid = new LinearLayout(c);
        grid.setOrientation(LinearLayout.VERTICAL);
        box.addView(grid);
        TextView selectedLabel = label(c, selected, 13,
                SahlUI.TEXT_DIM, true);
        box.addView(selectedLabel);
        Runnable rebuild = () -> {
            grid.removeAllViews();
            selectedLabel.setText(text(m.get("value")));
            LinearLayout rowView = null;
            for (int i = 0; i < colors.size(); i++) {
                if (i % 6 == 0) {
                    rowView = row(c);
                    grid.addView(rowView);
                }
                String color = text(colors.get(i));
                View swatch = new View(c);
                GradientDrawable g = SahlUI.rounded(
                        Color.parseColor(color), 999, c);
                boolean isSelected = color.equals(m.get("value"));
                g.setStroke(dp(c, isSelected ? 3 : 1),
                        isSelected ? SahlUI.ACCENT : SahlUI.OUTLINE);
                swatch.setBackground(g);
                swatch.setContentDescription("لون " + color);
                swatch.setOnClickListener(v ->
                        pressPaletteColor(box, color));
                LinearLayout.LayoutParams lp =
                        new LinearLayout.LayoutParams(dp(c, 44),
                                dp(c, 44));
                lp.setMargins(dp(c, 5), dp(c, 5), dp(c, 5), dp(c, 5));
                rowView.addView(swatch, lp);
            }
        };
        m.put("__redraw", rebuild);
        rebuild.run();
        return box;
    }
    public static Object paletteValue(Object view) {
        return handle(view, "لوحة_ألوان", "قيمة_لوحة_ألوان")
                .get("value");
    }
    private static Object palettePick(Object view, Object colorObj,
                                      boolean alwaysFire, String name) {
        Map<String, Object> m = handle(view, "لوحة_ألوان", name);
        List<?> colors = (List<?>) m.get("colors");
        String color;
        if (colorObj instanceof String
                && text(colorObj).trim().startsWith("#")) {
            color = text(colorObj).trim()
                    .toUpperCase(java.util.Locale.US);
            if (!colors.contains(color))
                throw new RuntimeException(
                        "لون مش في اللوحة «" + color + "»");
        } else {
            int idx = Math.max(0, Math.min(colors.size() - 1,
                    (int) num(colorObj)));
            color = text(colors.get(idx));
        }
        if (alwaysFire) {
            m.put("value", color);
            redraw(m);
            fire(m, color);
            return color;
        }
        setValue(m, "value", color);
        return color;
    }
    public static Object setPaletteColor(Object v, Object c) {
        return palettePick(v, c, false, "عين_لون_لوحة");
    }
    public static Object pressPaletteColor(Object v, Object c) {
        return palettePick(v, c, true, "اضغط_لون_لوحة");
    }

    // ---------------- إدخال رمز ----------------
    private static String cleanDigits(Object value) {
        String s = text(value);
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < s.length(); i++) {
            char ch = s.charAt(i);
            if (ch >= '٠' && ch <= '٩') ch = (char) ('0' + ch - '٠');
            if (ch >= '0' && ch <= '9') sb.append(ch);
        }
        return sb.toString();
    }
    public static Object otpInput(ViewGroup parent, Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 0, 1, "إدخال_رمز");
        int length = a.length > 0 ? (int) num(a[0]) : 6;
        if (length < 4 || length > 8)
            throw new RuntimeException(
                    "إدخال_رمز الطول من 4 لـ8 خانات");
        Context c = parent.getContext();
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        m.put("__ui40", "إدخال_رمز");
        m.put("length", (long) length);
        m.put("value", "");
        m.put("__cb", cb[0]);
        LinearLayout boxes = row(c);
        boxes.setGravity(Gravity.CENTER);
        box.addView(boxes);
        EditText input = new EditText(c);
        input.setInputType(InputType.TYPE_CLASS_NUMBER);
        input.setHint("اكتب الرمز");
        input.setTextSize(15 * SahlUI.FONT_SCALE);
        input.setTextColor(SahlUI.TEXT);
        input.setHintTextColor(SahlUI.TEXT_DIM);
        input.setTypeface(SahlUI.font(false));
        input.setBackground(bg(c, SahlUI.SURFACE_HIGH,
                SahlUI.RADIUS_SM));
        input.setPadding(dp(c, 14), dp(c, 10), dp(c, 14), dp(c, 10));
        input.setContentDescription("رمز التحقق");
        LinearLayout.LayoutParams ilp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT);
        ilp.setMargins(0, dp(c, 10), 0, 0);
        box.addView(input, ilp);
        boolean[] syncing = {false};
        Runnable rebuild = () -> {
            boxes.removeAllViews();
            String value = text(m.get("value"));
            for (int i = 0; i < length; i++) {
                boolean filled = i < value.length();
                TextView cell = label(c,
                        filled ? String.valueOf(value.charAt(i)) : "–",
                        18, filled ? SahlUI.TEXT : SahlUI.TEXT_DIM,
                        true);
                cell.setGravity(Gravity.CENTER);
                GradientDrawable g = SahlUI.rounded(
                        filled ? SahlUI.ACCENT_SOFT : SahlUI.SURFACE_HIGH,
                        SahlUI.RADIUS_SM, c);
                g.setStroke(dp(c, filled ? 2 : 1),
                        filled ? SahlUI.ACCENT : SahlUI.OUTLINE);
                cell.setBackground(g);
                LinearLayout.LayoutParams lp =
                        new LinearLayout.LayoutParams(dp(c, 44),
                                dp(c, 52));
                lp.setMargins(dp(c, 4), 0, dp(c, 4), 0);
                boxes.addView(cell, lp);
            }
            if (!syncing[0] && !input.getText().toString()
                    .equals(value)) {
                syncing[0] = true;
                input.setText(value);
                input.setSelection(value.length());
                syncing[0] = false;
            }
        };
        m.put("__redraw", rebuild);
        input.addTextChangedListener(new TextWatcher() {
            @Override public void beforeTextChanged(CharSequence s,
                    int start, int count, int after) {}
            @Override public void onTextChanged(CharSequence s,
                    int start, int before, int count) {}
            @Override public void afterTextChanged(Editable s) {
                if (!syncing[0]) setOtp(box, s.toString());
            }
        });
        rebuild.run();
        return box;
    }
    public static Object otpValue(Object view) {
        return handle(view, "إدخال_رمز", "قيمة_رمز").get("value");
    }
    private static Object otpSet(Map<String, Object> m, String digits) {
        int length = ((Number) m.get("length")).intValue();
        boolean wasComplete = text(m.get("value")).length() == length;
        String value = digits.length() > length
                ? digits.substring(0, length) : digits;
        m.put("value", value);
        redraw(m);
        if (value.length() == length && !wasComplete)
            fire(m, value);
        return value;
    }
    public static Object setOtp(Object view, Object digits) {
        Map<String, Object> m = handle(view, "إدخال_رمز", "عين_رمز");
        return otpSet(m, cleanDigits(digits));
    }
    public static Object appendOtpDigit(Object view, Object digit) {
        Map<String, Object> m = handle(view, "إدخال_رمز",
                "اضف_رقم_رمز");
        String digits = cleanDigits(digit);
        if (digits.isEmpty())
            throw new RuntimeException(
                    "اضف_رقم_رمز محتاج رقماً واحداً");
        return otpSet(m, text(m.get("value")) + digits.charAt(0));
    }
    public static Object backspaceOtp(Object view) {
        Map<String, Object> m = handle(view, "إدخال_رمز",
                "امسح_رقم_رمز");
        String value = text(m.get("value"));
        value = value.isEmpty() ? ""
                : value.substring(0, value.length() - 1);
        m.put("value", value);
        redraw(m);
        return value;
    }
    public static Object clearOtp(Object view) {
        Map<String, Object> m = handle(view, "إدخال_رمز", "امسح_رمز");
        m.put("value", "");
        redraw(m);
        return "";
    }
    public static Object otpComplete(Object view) {
        Map<String, Object> m = handle(view, "إدخال_رمز",
                "هل_رمز_كامل");
        return text(m.get("value")).length()
                == ((Number) m.get("length")).intValue();
    }

    // ---------------- لوحة توقيع ----------------
    private static final class SignatureView extends View {
        final Map<String, Object> m;
        final List<Path> strokes = new ArrayList<>();
        Path current;
        SignatureView(Context c, Map<String, Object> m) {
            super(c);
            this.m = m;
            setContentDescription("لوحة توقيع، ارسم بإصبعك");
        }
        @Override protected void onMeasure(int w, int h) {
            setMeasuredDimension(MeasureSpec.getSize(w),
                    dp(getContext(), 170));
        }
        @Override protected void onDraw(Canvas canvas) {
            super.onDraw(canvas);
            Paint guide = new Paint(Paint.ANTI_ALIAS_FLAG);
            guide.setColor(SahlUI.OUTLINE);
            guide.setStrokeWidth(dp(getContext(), 1));
            float y = getHeight() - dp(getContext(), 28);
            canvas.drawLine(dp(getContext(), 16), y,
                    getWidth() - dp(getContext(), 16), y, guide);
            Paint ink = new Paint(Paint.ANTI_ALIAS_FLAG);
            ink.setColor(SahlUI.TEXT);
            ink.setStrokeWidth(dp(getContext(), 3));
            ink.setStyle(Paint.Style.STROKE);
            ink.setStrokeCap(Paint.Cap.ROUND);
            ink.setStrokeJoin(Paint.Join.ROUND);
            for (Path p : strokes) canvas.drawPath(p, ink);
            if (current != null) canvas.drawPath(current, ink);
        }
        @Override public boolean onTouchEvent(MotionEvent e) {
            switch (e.getAction()) {
                case MotionEvent.ACTION_DOWN:
                    current = new Path();
                    current.moveTo(e.getX(), e.getY());
                    getParent().requestDisallowInterceptTouchEvent(true);
                    invalidate();
                    return true;
                case MotionEvent.ACTION_MOVE:
                    if (current != null) {
                        current.lineTo(e.getX(), e.getY());
                        invalidate();
                    }
                    return true;
                case MotionEvent.ACTION_UP:
                case MotionEvent.ACTION_CANCEL:
                    if (current != null) {
                        strokes.add(current);
                        current = null;
                        m.put("value", (long) strokes.size());
                        fire(m, (long) strokes.size());
                        invalidate();
                    }
                    return true;
                default:
                    return super.onTouchEvent(e);
            }
        }
    }
    public static Object signaturePad(ViewGroup parent,
                                      Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 0, 1, "لوحة_توقيع");
        String title = a.length > 0 ? text(a[0]) : "التوقيع";
        Context c = parent.getContext();
        LinearLayout box = card(parent);
        Map<String, Object> m = state(box);
        m.put("__ui40", "لوحة_توقيع");
        m.put("title", title);
        m.put("value", 0L);
        m.put("__cb", cb[0]);
        LinearLayout head = row(c);
        TextView titleView = label(c, title, 15, SahlUI.TEXT, true);
        head.addView(titleView, weight());
        TextView clear = pill(c, "امسح", false);
        clear.setOnClickListener(v -> clearSignature(box));
        head.addView(clear);
        box.addView(head);
        SignatureView view = new SignatureView(c, m);
        view.setBackground(bg(c, SahlUI.SURFACE_HIGH, SahlUI.RADIUS_SM));
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.setMargins(0, dp(c, 10), 0, 0);
        box.addView(view, lp);
        m.put("__signature_view", view);
        m.put("__redraw", (Runnable) view::invalidate);
        return box;
    }
    public static Object signatureValue(Object view) {
        return handle(view, "لوحة_توقيع", "قيمة_توقيع").get("value");
    }
    public static Object addSignatureStroke(Object view) {
        Map<String, Object> m = handle(view, "لوحة_توقيع",
                "ضف_خط_توقيع");
        SignatureView sig = (SignatureView) m.get("__signature_view");
        long count = ((Number) m.get("value")).longValue() + 1;
        if (sig != null) {
            Context c = sig.getContext();
            Path p = new Path();
            float y = dp(c, 60) + (count % 5) * dp(c, 14);
            p.moveTo(dp(c, 30), y);
            p.quadTo(dp(c, 110), y - dp(c, 26), dp(c, 190), y);
            sig.strokes.add(p);
            count = sig.strokes.size();
        }
        m.put("value", count);
        redraw(m);
        fire(m, count);
        return count;
    }
    public static Object clearSignature(Object view) {
        Map<String, Object> m = handle(view, "لوحة_توقيع",
                "امسح_توقيع");
        SignatureView sig = (SignatureView) m.get("__signature_view");
        if (sig != null) {
            sig.strokes.clear();
            sig.current = null;
        }
        m.put("value", 0L);
        redraw(m);
        return 0L;
    }
    public static Object signatureEmpty(Object view) {
        Map<String, Object> m = handle(view, "لوحة_توقيع",
                "هل_توقيع_فاضي");
        return ((Number) m.get("value")).longValue() == 0;
    }
}
