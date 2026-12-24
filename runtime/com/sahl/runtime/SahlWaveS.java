package com.sahl.runtime;

import android.app.Activity;
import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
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
import android.widget.TextView;

import java.io.InputStream;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * موجة S — أندرويد وتصميم: رسوم رصاصة هدف ومنحدر ودمبل
 * وأعمدة نقطية (Canvas)، منتقيات منطقة زمنية ولغة واجهة
 * ونظام وحدات وتباين، لوحة رمز سري وحقل رمز ترويجي،
 * وبطاقات زجاجية وصفة وفندق ودورة ومحفظة ورحلة وطلب.
 * نفس دلالات wave_s.py.
 * حدود: البطاقات حالة وحسابات محلية من بيانات معطاة،
 * مش حجز ولا دفع ولا تتبع ولا بنك حقيقي؛ لوحة الرمز
 * حالة إدخال مقنعة بس، مش مصادقة ولا تخزين آمن؛
 * المناطق الزمنية إزاحات قياسية من غير توقيت صيفي؛
 * الزجاج تدرج شفاف بلمعة وحدود، والضبابية الحقيقية
 * في زجاج_سائل (موجة 13) على API 31+.
 */
public final class SahlWaveS {
    private SahlWaveS() {}

    private static final int[] PALETTE = {
        0xFF256B57, 0xFF4E8A74, 0xFF8A6D3B,
        0xFF2C6E7F, 0xFF7FB894, 0xFFB08968,
        0xFF5B7A6F, 0xFF9C7B54};
    private static final String[][] TIMEZONES = {
        {"Africa/Cairo", "القاهرة", "120"},
        {"Asia/Riyadh", "الرياض", "180"},
        {"Asia/Dubai", "دبي", "240"},
        {"Asia/Kuwait", "الكويت", "180"},
        {"Europe/London", "لندن", "0"},
        {"Europe/Paris", "باريس", "60"},
        {"America/New_York", "نيويورك", "-300"},
        {"Asia/Tokyo", "طوكيو", "540"}};
    private static final String[][] LANGUAGES = {
        {"ar-EG", "عربي مصري", "rtl"}, {"ar", "عربي", "rtl"},
        {"en", "English", "ltr"}, {"fr", "Français", "ltr"},
        {"de", "Deutsch", "ltr"}, {"es", "Español", "ltr"}};
    private static final String[][] UNIT_SYSTEMS = {
        {"metric", "متري"}, {"imperial", "إمبراطوري"}};
    private static final String[][] CONTRASTS = {
        {"عادي", "1"}, {"عالي", "1.25"}, {"أقصى", "1.5"}};
    private static final String[] ORDER_STATUSES = {
        "اتأكد", "بيتجهز", "في الطريق", "اتسلم"};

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
        return norm(Math.round(v * 100.0) / 100.0);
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
    private static LinearLayout dynamic(LinearLayout box,
                                        Map<String, Object> m) {
        LinearLayout dyn = new LinearLayout(box.getContext());
        dyn.setOrientation(LinearLayout.VERTICAL);
        box.addView(dyn, SahlUI.lp(box, 4));
        return dyn;
    }
    private static void imageInto(LinearLayout dyn,
                                  Map<String, Object> m,
                                  String imageKey, String nameKey) {
        Context c = dyn.getContext();
        Bitmap bitmap = assetBitmap(text(m.get(imageKey)));
        if (bitmap != null) {
            ImageView image = new ImageView(c);
            image.setImageBitmap(bitmap);
            image.setScaleType(ImageView.ScaleType.CENTER_CROP);
            image.setContentDescription(text(m.get(nameKey)));
            dyn.addView(image, new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT, dp(c, 170)));
        }
    }

    // ---------------- دوال نقية (مفسر = Java بالحرف) ----------------
    public static Object bulletAttainment(Object value, Object target) {
        double goal = num(target);
        if (goal <= 0) return 0L;
        return round1(Math.max(0, num(value)) / goal * 100);
    }
    public static Object slopeChange(Object before, Object after) {
        return round1(num(after) - num(before));
    }
    public static Object dumbbellRange(Object low, Object high) {
        return round1(Math.abs(num(high) - num(low)));
    }
    public static Object timezoneOffset(Object zone) {
        String wanted = text(zone).trim();
        for (String[] tz : TIMEZONES)
            if (tz[0].equals(wanted))
                return (long) Integer.parseInt(tz[2]);
        return 9999L;
    }
    public static Object languageCodeDirection(Object lang) {
        String wanted = text(lang).trim();
        for (String[] language : LANGUAGES)
            if (language[0].equals(wanted)) return language[2];
        return "";
    }
    public static Object convertUnitSystem(Object value, Object kind) {
        double amount = num(value);
        String mode = text(kind).trim().toLowerCase();
        switch (mode) {
            case "km_mi": return round2(amount * 0.621371);
            case "mi_km": return round2(amount / 0.621371);
            case "kg_lb": return round2(amount * 2.20462);
            case "lb_kg": return round2(amount / 2.20462);
            case "c_f": return round1(amount * 9 / 5 + 32);
            case "f_c": return round1((amount - 32) * 5 / 9);
            default: return 0L;
        }
    }
    public static Object normalizePromo(Object value) {
        return text(value).replaceAll("[\\s\\-_]", "").toUpperCase();
    }
    public static Object isValidPromo(Object value) {
        return text(normalizePromo(value)).matches("[A-Z0-9]{4,12}");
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
    public static Object flightDurationMinutes(Object depart,
                                               Object arrive) {
        long start = timeMinutes(depart);
        long end = timeMinutes(arrive);
        if (start < 0 || end < 0) return -1L;
        if (end < start) end += 1440;
        return end - start;
    }
    public static Object orderProgress(Object status) {
        String wanted = text(status).trim();
        for (int i = 0; i < ORDER_STATUSES.length; i++)
            if (ORDER_STATUSES[i].equals(wanted))
                return round1((i + 1) * 100.0 / ORDER_STATUSES.length);
        return -1L;
    }
    public static Object androidSComponents() {
        return new ArrayList<>(Arrays.asList(
                "رسم_رصاصة_هدف", "رسم_منحدر", "رسم_دمبل",
                "رسم_أعمدة_نقطية", "منتقي_منطقة_زمنية",
                "منتقي_لغة_واجهة", "منتقي_نظام_وحدات",
                "لوحة_رمز_سري", "حقل_رمز_ترويجي",
                "منتقي_تباين_واجهة", "بطاقة_وصفة_زجاجية",
                "بطاقة_فندق_زجاجية", "بطاقة_دورة_زجاجية",
                "بطاقة_محفظة_زجاجية", "بطاقة_رحلة_زجاجية",
                "بطاقة_طلب_زجاجية"));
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
    private static List<Map<String, Object>> validateBullet(Object v) {
        List<Map<String, Object>> out = rows(v, 2, 8, "رسم_رصاصة_هدف",
                new String[][]{{"قيمة", "value"}, {"هدف", "target"}});
        for (Map<String, Object> r : out) {
            if (num(r.get("قيمة")) < 0 || num(r.get("هدف")) <= 0)
                throw new RuntimeException(
                        "رسم_رصاصة_هدف القيمة مش سالبة والهدف موجب");
            r.put("تحقق", bulletAttainment(r.get("قيمة"),
                                           r.get("هدف")));
        }
        return out;
    }
    private static List<Map<String, Object>> validateSlope(Object v) {
        List<Map<String, Object>> out = rows(v, 2, 8, "رسم_منحدر",
                new String[][]{{"قبل", "before"}, {"بعد", "after"}});
        for (Map<String, Object> r : out)
            r.put("فرق", slopeChange(r.get("قبل"), r.get("بعد")));
        return out;
    }
    private static List<Map<String, Object>> validateDumbbell(Object v) {
        List<Map<String, Object>> out = rows(v, 2, 8, "رسم_دمبل",
                new String[][]{{"أدنى", "low"}, {"أعلى", "high"}});
        for (Map<String, Object> r : out) {
            if (num(r.get("أعلى")) < num(r.get("أدنى")))
                throw new RuntimeException(
                        "رسم_دمبل الأعلى لازم أكبر من الأدنى أو يساويه");
            r.put("مدى", dumbbellRange(r.get("أدنى"), r.get("أعلى")));
        }
        return out;
    }
    private static List<Map<String, Object>> validateLollipop(Object v) {
        List<Map<String, Object>> out = rows(v, 2, 10,
                "رسم_أعمدة_نقطية",
                new String[][]{{"قيمة", "value"}});
        for (Map<String, Object> r : out)
            if (num(r.get("قيمة")) < 0)
                throw new RuntimeException(
                        "قيم رسم_أعمدة_نقطية ماينفعش تكون سالبة");
        return out;
    }

    // ---------------- رسوم Canvas ----------------
    private static final class ChartSView extends View {
        private final Map<String, Object> m;
        private final String kind;
        ChartSView(Context c, Map<String, Object> state, String kind) {
            super(c);
            this.m = state;
            this.kind = kind;
            setContentDescription(kind);
        }
        @Override protected void onMeasure(int w, int h) {
            int width = MeasureSpec.getSize(w);
            if (width <= 0) width = dp(getContext(), 320);
            setMeasuredDimension(width, dp(getContext(), 220));
        }
        @SuppressWarnings("unchecked")
        @Override protected void onDraw(Canvas canvas) {
            super.onDraw(canvas);
            Context c = getContext();
            Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
            List<Map<String, Object>> rows =
                    (List<Map<String, Object>>) m.get("value");
            if (rows == null || rows.isEmpty()) return;
            float pad = dp(c, 12), w = getWidth() - pad * 2;
            float top = dp(c, 14), bottom = getHeight() - dp(c, 30);
            float height = Math.max(1, bottom - top);
            if ("رصاصة".equals(kind)) {
                float slot = height / rows.size();
                for (int i = 0; i < rows.size(); i++) {
                    Map<String, Object> r = rows.get(i);
                    double scale = Math.max(num(r.get("هدف")),
                                            num(r.get("قيمة")));
                    float y = top + i * slot + slot * 0.22f;
                    float barH = slot * 0.42f;
                    p.setStyle(Paint.Style.FILL);
                    p.setColor(0xFFDCEBE2);
                    canvas.drawRoundRect(new RectF(pad, y, pad + w,
                            y + barH), dp(c, 8), dp(c, 8), p);
                    p.setColor(PALETTE[i % PALETTE.length]);
                    float valueW = (float) (w * num(r.get("قيمة"))
                            / scale);
                    canvas.drawRoundRect(new RectF(pad, y,
                            pad + Math.max(dp(c, 6), valueW), y + barH),
                            dp(c, 8), dp(c, 8), p);
                    float targetX = pad + (float) (w
                            * num(r.get("هدف")) / scale);
                    p.setColor(SahlUI.TEXT);
                    p.setStrokeWidth(dp(c, 3));
                    canvas.drawLine(targetX, y - dp(c, 4), targetX,
                            y + barH + dp(c, 4), p);
                    p.setTextSize(dp(c, 11.5f));
                    p.setTextAlign(Paint.Align.RIGHT);
                    canvas.drawText(text(r.get("عنوان")) + " "
                            + text(r.get("تحقق")) + "%",
                            pad + w, y - dp(c, 3), p);
                }
            } else if ("منحدر".equals(kind)) {
                double lo = Double.POSITIVE_INFINITY;
                double hi = Double.NEGATIVE_INFINITY;
                for (Map<String, Object> r : rows) {
                    lo = Math.min(lo, Math.min(num(r.get("قبل")),
                                               num(r.get("بعد"))));
                    hi = Math.max(hi, Math.max(num(r.get("قبل")),
                                               num(r.get("بعد"))));
                }
                if (hi == lo) hi = lo + 1;
                float x1 = pad + w * 0.22f, x2 = pad + w * 0.78f;
                for (int i = 0; i < rows.size(); i++) {
                    Map<String, Object> r = rows.get(i);
                    float y1 = bottom - (float) (height
                            * (num(r.get("قبل")) - lo) / (hi - lo));
                    float y2 = bottom - (float) (height
                            * (num(r.get("بعد")) - lo) / (hi - lo));
                    p.setStyle(Paint.Style.STROKE);
                    p.setStrokeWidth(dp(c, 3));
                    p.setColor(PALETTE[i % PALETTE.length]);
                    canvas.drawLine(x1, y1, x2, y2, p);
                    p.setStyle(Paint.Style.FILL);
                    canvas.drawCircle(x1, y1, dp(c, 6), p);
                    canvas.drawCircle(x2, y2, dp(c, 6), p);
                    p.setColor(SahlUI.TEXT);
                    p.setTextSize(dp(c, 11.5f));
                    p.setTextAlign(Paint.Align.RIGHT);
                    canvas.drawText(text(r.get("عنوان")), x1 - dp(c, 10),
                            y1 + dp(c, 4), p);
                    p.setTextAlign(Paint.Align.LEFT);
                    canvas.drawText(text(r.get("بعد")), x2 + dp(c, 10),
                            y2 + dp(c, 4), p);
                }
                p.setColor(SahlUI.TEXT_DIM);
                p.setTextSize(dp(c, 11));
                p.setTextAlign(Paint.Align.CENTER);
                canvas.drawText("قبل", x1, bottom + dp(c, 18), p);
                canvas.drawText("بعد", x2, bottom + dp(c, 18), p);
            } else if ("دمبل".equals(kind)) {
                double lo = Double.POSITIVE_INFINITY;
                double hi = Double.NEGATIVE_INFINITY;
                for (Map<String, Object> r : rows) {
                    lo = Math.min(lo, num(r.get("أدنى")));
                    hi = Math.max(hi, num(r.get("أعلى")));
                }
                if (hi == lo) hi = lo + 1;
                float slot = height / rows.size();
                for (int i = 0; i < rows.size(); i++) {
                    Map<String, Object> r = rows.get(i);
                    float y = top + i * slot + slot / 2;
                    float x1 = pad + (float) (w
                            * (num(r.get("أدنى")) - lo) / (hi - lo));
                    float x2 = pad + (float) (w
                            * (num(r.get("أعلى")) - lo) / (hi - lo));
                    p.setStyle(Paint.Style.STROKE);
                    p.setStrokeWidth(dp(c, 5));
                    p.setColor(0xFFBFD8CC);
                    canvas.drawLine(x1, y, x2, y, p);
                    p.setStyle(Paint.Style.FILL);
                    p.setColor(PALETTE[i % PALETTE.length]);
                    canvas.drawCircle(x1, y, dp(c, 8), p);
                    canvas.drawCircle(x2, y, dp(c, 8), p);
                    p.setColor(SahlUI.TEXT);
                    p.setTextSize(dp(c, 11.5f));
                    p.setTextAlign(Paint.Align.RIGHT);
                    canvas.drawText(text(r.get("عنوان")) + " "
                            + text(r.get("أدنى")) + "–"
                            + text(r.get("أعلى")), pad + w,
                            y - dp(c, 12), p);
                }
            } else {
                double max = 0;
                for (Map<String, Object> r : rows)
                    max = Math.max(max, num(r.get("قيمة")));
                if (max == 0) max = 1;
                float slot = w / rows.size();
                for (int i = 0; i < rows.size(); i++) {
                    Map<String, Object> r = rows.get(i);
                    float x = pad + i * slot + slot / 2;
                    float y = bottom - (float) (height
                            * num(r.get("قيمة")) / max);
                    p.setStyle(Paint.Style.STROKE);
                    p.setStrokeWidth(dp(c, 4));
                    p.setColor(PALETTE[i % PALETTE.length]);
                    canvas.drawLine(x, bottom, x, y, p);
                    p.setStyle(Paint.Style.FILL);
                    canvas.drawCircle(x, y, dp(c, 9), p);
                    p.setColor(SahlUI.TEXT);
                    p.setTextSize(dp(c, 11.5f));
                    p.setTextAlign(Paint.Align.CENTER);
                    canvas.drawText(text(r.get("قيمة")), x,
                            y - dp(c, 14), p);
                    p.setColor(SahlUI.TEXT_DIM);
                    p.setTextSize(dp(c, 10.5f));
                    canvas.drawText(text(r.get("عنوان")), x,
                            bottom + dp(c, 17), p);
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
        ChartSView view = new ChartSView(parent.getContext(), m,
                                         drawKind);
        view.setContentDescription(title);
        box.addView(view, SahlUI.lp(box, 8));
        m.put("__redraw", (Runnable) view::invalidate);
        return box;
    }
    private interface ValidatorS {
        List<Map<String, Object>> validate(Object v);
    }
    private static Object titledChart(ViewGroup parent, Object[] args,
                                      String kind, String drawKind,
                                      String title,
                                      ValidatorS validator) {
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
                                       ValidatorS validator) {
        Map<String, Object> m = handle(view, kind, name);
        m.put("value", validator.validate(value));
        redraw(m);
        Object out = titledValue(view, kind, name);
        fire(m, out);
        return out;
    }
    @SuppressWarnings("unchecked")
    private static Object titledBest(Object view, String kind,
                                     String name, String key) {
        List<Map<String, Object>> rows =
                (List<Map<String, Object>>) handle(view, kind, name)
                        .get("value");
        Map<String, Object> best = null;
        for (Map<String, Object> r : rows)
            if (best == null || num(r.get(key)) > num(best.get(key)))
                best = r;
        return new LinkedHashMap<>(best);
    }
    public static Object bulletChart(ViewGroup parent,
                                     Object... args) {
        return titledChart(parent, args, "رسم_رصاصة_هدف", "رصاصة",
                "رسم رصاصة هدف", SahlWaveS::validateBullet);
    }
    public static Object bulletValue(Object view) {
        return titledValue(view, "رسم_رصاصة_هدف", "قيمة_رصاصة");
    }
    public static Object updateBullet(Object view, Object value) {
        return titledUpdate(view, value, "رسم_رصاصة_هدف",
                "حدث_رصاصة", SahlWaveS::validateBullet);
    }
    @SuppressWarnings("unchecked")
    public static Object bulletAverage(Object view) {
        List<Map<String, Object>> rows =
                (List<Map<String, Object>>) handle(
                        view, "رسم_رصاصة_هدف", "متوسط_تحقق_رصاصة")
                        .get("value");
        double total = 0;
        for (Map<String, Object> r : rows)
            total += num(r.get("تحقق"));
        return round1(total / rows.size());
    }
    public static Object slopeChart(ViewGroup parent, Object... args) {
        return titledChart(parent, args, "رسم_منحدر", "منحدر",
                "رسم منحدر", SahlWaveS::validateSlope);
    }
    public static Object slopeValue(Object view) {
        return titledValue(view, "رسم_منحدر", "قيمة_منحدر");
    }
    public static Object updateSlope(Object view, Object value) {
        return titledUpdate(view, value, "رسم_منحدر", "حدث_منحدر",
                SahlWaveS::validateSlope);
    }
    public static Object slopeBiggestGain(Object view) {
        return titledBest(view, "رسم_منحدر", "أكبر_صعود_منحدر", "فرق");
    }
    public static Object dumbbellChart(ViewGroup parent,
                                       Object... args) {
        return titledChart(parent, args, "رسم_دمبل", "دمبل",
                "رسم دمبل", SahlWaveS::validateDumbbell);
    }
    public static Object dumbbellValue(Object view) {
        return titledValue(view, "رسم_دمبل", "قيمة_دمبل");
    }
    public static Object updateDumbbell(Object view, Object value) {
        return titledUpdate(view, value, "رسم_دمبل", "حدث_دمبل",
                SahlWaveS::validateDumbbell);
    }
    public static Object dumbbellWidest(Object view) {
        return titledBest(view, "رسم_دمبل", "أوسع_مدى_دمبل", "مدى");
    }
    public static Object lollipopChart(ViewGroup parent,
                                       Object... args) {
        return titledChart(parent, args, "رسم_أعمدة_نقطية", "نقطية",
                "رسم أعمدة نقطية", SahlWaveS::validateLollipop);
    }
    public static Object lollipopValue(Object view) {
        return titledValue(view, "رسم_أعمدة_نقطية",
                           "قيمة_أعمدة_نقطية");
    }
    public static Object updateLollipop(Object view, Object value) {
        return titledUpdate(view, value, "رسم_أعمدة_نقطية",
                "حدث_أعمدة_نقطية", SahlWaveS::validateLollipop);
    }
    public static Object lollipopTop(Object view) {
        return titledBest(view, "رسم_أعمدة_نقطية", "أعلى_عمود_نقطي",
                          "قيمة");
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
        LinearLayout dyn = dynamic(box, m);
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
        String next;
        if (value instanceof String && !codes.contains(text(value)))
            throw new RuntimeException(name + " " + label
                    + " «" + text(value) + "»");
        next = codes.get(indexOf(codes, value, label));
        setValue(m, "value", next);
        return next;
    }
    public static Object timezonePicker(ViewGroup parent,
                                        Object... args) {
        return picker(parent, args, "منتقي_منطقة_زمنية", TIMEZONES,
                "Africa/Cairo", "schedule",
                "منطقة زمنية مش معروفة", 4);
    }
    public static Object timezoneValue(Object view) {
        return handle(view, "منتقي_منطقة_زمنية",
                      "قيمة_منطقة_زمنية").get("value");
    }
    public static Object setTimezone(Object view, Object value) {
        return pickerSet(view, value, "منتقي_منطقة_زمنية", TIMEZONES,
                "عين_منطقة_زمنية", "منطقة زمنية مش معروفة");
    }
    public static Object timezonePickerOffset(Object view) {
        return timezoneOffset(timezoneValue(view));
    }
    public static Object languagePicker(ViewGroup parent,
                                        Object... args) {
        return picker(parent, args, "منتقي_لغة_واجهة", LANGUAGES,
                "ar-EG", "language", "لغة واجهة مش معروفة", 3);
    }
    public static Object languageValue(Object view) {
        return handle(view, "منتقي_لغة_واجهة",
                      "قيمة_لغة_واجهة").get("value");
    }
    public static Object setLanguage(Object view, Object value) {
        return pickerSet(view, value, "منتقي_لغة_واجهة", LANGUAGES,
                "عين_لغة_واجهة", "لغة واجهة مش معروفة");
    }
    public static Object languagePickerDirection(Object view) {
        return languageCodeDirection(languageValue(view));
    }
    public static Object unitSystemPicker(ViewGroup parent,
                                          Object... args) {
        return picker(parent, args, "منتقي_نظام_وحدات", UNIT_SYSTEMS,
                "metric", "tune", "نظام وحدات مش معروف", 2);
    }
    public static Object unitSystemValue(Object view) {
        return handle(view, "منتقي_نظام_وحدات",
                      "قيمة_نظام_وحدات").get("value");
    }
    public static Object setUnitSystem(Object view, Object value) {
        return pickerSet(view, value, "منتقي_نظام_وحدات", UNIT_SYSTEMS,
                "عين_نظام_وحدات", "نظام وحدات مش معروف");
    }
    public static Object unitSystemDistance(Object view) {
        return "metric".equals(unitSystemValue(view)) ? "كم" : "ميل";
    }
    public static Object contrastPicker(ViewGroup parent,
                                        Object... args) {
        return picker(parent, args, "منتقي_تباين_واجهة", CONTRASTS,
                "عادي", "palette", "تباين مش معروف", 3);
    }
    public static Object contrastValue(Object view) {
        return handle(view, "منتقي_تباين_واجهة",
                      "قيمة_تباين_واجهة").get("value");
    }
    public static Object setContrast(Object view, Object value) {
        return pickerSet(view, value, "منتقي_تباين_واجهة", CONTRASTS,
                "عين_تباين_واجهة", "تباين مش معروف");
    }
    public static Object contrastFactor(Object view) {
        String value = text(contrastValue(view));
        for (String[] contrast : CONTRASTS)
            if (contrast[0].equals(value))
                return norm(Double.parseDouble(contrast[1]));
        return 1L;
    }

    private static Map<String, Object> pinValueMap(
            Map<String, Object> m) {
        String digits = text(m.get("digits"));
        long length = (long) num(m.get("length"));
        StringBuilder masked = new StringBuilder();
        for (int i = 0; i < digits.length(); i++) masked.append("•");
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("مقنع", masked.toString());
        out.put("عدد", (long) digits.length());
        out.put("طول", length);
        out.put("اكتمل", digits.length() >= length);
        return out;
    }
    public static Object pinPad(ViewGroup parent, Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "لوحة_رمز_سري");
        long length = a.length > 1
                ? (long) num(clamp(a[1], 4, 8)) : 4;
        LinearLayout box = card(parent, false);
        Map<String, Object> m = state(box);
        m.put("__uis", "لوحة_رمز_سري");
        m.put("title", text(a[0]));
        m.put("digits", "");
        m.put("length", length);
        m.put("__cb", cb[0]);
        head(box, "security", text(a[0]));
        LinearLayout dyn = dynamic(box, m);
        m.put("__redraw", (Runnable) () -> {
            dyn.removeAllViews();
            Context c = dyn.getContext();
            Map<String, Object> value = pinValueMap(m);
            TextView dots = label(c,
                    text(value.get("مقنع")).isEmpty()
                            ? "ادخل الرمز" : text(value.get("مقنع")),
                    20f, SahlUI.TEXT, true);
            dots.setGravity(Gravity.CENTER);
            dyn.addView(dots, SahlUI.lp(dyn, 8));
            String[] keys = {"1", "2", "3", "4", "5", "6",
                             "7", "8", "9", "مسح", "0", "حذف"};
            LinearLayout current = null;
            for (int i = 0; i < keys.length; i++) {
                if (i % 3 == 0) {
                    current = row(c);
                    dyn.addView(current, SahlUI.lp(dyn, 6));
                }
                String key = keys[i];
                TextView button = pill(c, key, false);
                button.setOnClickListener(v -> {
                    if ("مسح".equals(key)) clearPin(box);
                    else if ("حذف".equals(key)) backspacePinDigit(box);
                    else pressPinDigit(box, key);
                });
                LinearLayout.LayoutParams lp = weight();
                lp.setMarginEnd(dp(c, 6));
                current.addView(button, lp);
            }
        });
        redraw(m);
        return box;
    }
    public static Object pinValue(Object view) {
        return pinValueMap(handle(view, "لوحة_رمز_سري",
                                  "قيمة_رمز_سري"));
    }
    public static Object pressPinDigit(Object view, Object digitRaw) {
        Map<String, Object> m = handle(view, "لوحة_رمز_سري",
                                       "اضغط_رقم_رمز");
        String digit = text(digitRaw).trim();
        if (digit.length() != 1 || !Character.isDigit(digit.charAt(0)))
            throw new RuntimeException(
                    "اضغط_رقم_رمز بياخد رقماً واحداً");
        String digits = text(m.get("digits"));
        if (digits.length() < (long) num(m.get("length"))) {
            m.put("digits", digits + digit);
            redraw(m);
            fire(m, pinValueMap(m));
        }
        return pinValueMap(m);
    }
    public static Object backspacePinDigit(Object view) {
        Map<String, Object> m = handle(view, "لوحة_رمز_سري",
                                       "احذف_رقم_رمز");
        String digits = text(m.get("digits"));
        if (!digits.isEmpty()) {
            m.put("digits", digits.substring(0, digits.length() - 1));
            redraw(m);
            fire(m, pinValueMap(m));
        }
        return pinValueMap(m);
    }
    public static Object clearPin(Object view) {
        Map<String, Object> m = handle(view, "لوحة_رمز_سري",
                                       "امسح_كل_رمز");
        if (!text(m.get("digits")).isEmpty()) {
            m.put("digits", "");
            redraw(m);
            fire(m, pinValueMap(m));
        }
        return pinValueMap(m);
    }
    public static Object pinComplete(Object view) {
        return pinValueMap(handle(view, "لوحة_رمز_سري",
                                  "هل_اكتمل_رمز")).get("اكتمل");
    }

    public static Object promoCodeInput(ViewGroup parent,
                                        Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 1, 2, "حقل_رمز_ترويجي");
        String value = a.length > 1 ? text(normalizePromo(a[1])) : "";
        if (!value.isEmpty()
                && !Boolean.TRUE.equals(isValidPromo(value)))
            throw new RuntimeException(
                    "حقل_رمز_ترويجي صيغة مش صالحة «" + value + "»");
        LinearLayout box = card(parent, false);
        Map<String, Object> m = state(box);
        m.put("__uis", "حقل_رمز_ترويجي");
        m.put("title", text(a[0]));
        m.put("value", value);
        m.put("__cb", cb[0]);
        head(box, "star", text(a[0]));
        Context c = parent.getContext();
        EditText field = new EditText(c);
        field.setText(value);
        field.setHint("SAHL2026");
        field.setSingleLine(true);
        field.setInputType(InputType.TYPE_CLASS_TEXT
                | InputType.TYPE_TEXT_FLAG_CAP_CHARACTERS);
        field.setTextSize(15f * SahlUI.FONT_SCALE);
        field.setTextColor(SahlUI.TEXT);
        field.setTypeface(SahlUI.font(false));
        field.setPadding(dp(c, 14), dp(c, 10), dp(c, 14), dp(c, 10));
        field.setBackground(bg(c, SahlUI.SURFACE_HIGH, 16));
        field.setContentDescription(text(a[0]));
        box.addView(field, SahlUI.lp(box, 8));
        TextView status = label(c, "", 12.5f, SahlUI.TEXT_DIM, false);
        box.addView(status, SahlUI.lp(box, 4));
        Runnable refresh = () -> {
            String current = text(m.get("value"));
            status.setText(current.isEmpty() ? "اكتب رمزاً من 4 لـ12"
                    : Boolean.TRUE.equals(isValidPromo(current))
                            ? "الصيغة صالحة" : "الصيغة مش صالحة");
            if (!current.equals(field.getText().toString()))
                field.setText(current);
        };
        m.put("__redraw", refresh);
        field.addTextChangedListener(new TextWatcher() {
            @Override public void beforeTextChanged(CharSequence s,
                    int start, int count, int after) { }
            @Override public void onTextChanged(CharSequence s,
                    int start, int before, int count) { }
            @Override public void afterTextChanged(Editable s) {
                String next = text(normalizePromo(s.toString()));
                if (!next.equals(m.get("value"))) {
                    m.put("value", next);
                    refresh.run();
                    fire(m, next);
                }
            }
        });
        refresh.run();
        return box;
    }
    public static Object promoValue(Object view) {
        return handle(view, "حقل_رمز_ترويجي",
                      "قيمة_رمز_ترويجي").get("value");
    }
    public static Object setPromo(Object view, Object value) {
        Map<String, Object> m = handle(view, "حقل_رمز_ترويجي",
                                       "عين_رمز_ترويجي");
        String next = text(normalizePromo(value));
        if (!next.isEmpty()
                && !Boolean.TRUE.equals(isValidPromo(next)))
            throw new RuntimeException(
                    "عين_رمز_ترويجي صيغة مش صالحة «" + next + "»");
        setValue(m, "value", next);
        return next;
    }
    public static Object promoValid(Object view) {
        return isValidPromo(promoValue(view));
    }

    // ---------------- بطاقات زجاجية ----------------
    private static Map<String, Object> recipeValue(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("دقائق", m.get("minutes"));
        out.put("صورة", m.get("image"));
        out.put("حصص", m.get("servings"));
        out.put("مستوى", m.get("level"));
        out.put("مفضلة", m.get("favorite"));
        return out;
    }
    public static Object glassRecipeCard(ViewGroup parent,
                                         Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 2, 5, "بطاقة_وصفة_زجاجية");
        long minutes = (long) num(a[1]);
        if (minutes <= 0) throw new RuntimeException(
                "وقت الوصفة لازم يكون موجباً");
        LinearLayout box = card(parent, true);
        Map<String, Object> m = state(box);
        m.put("__uis", "بطاقة_وصفة_زجاجية");
        m.put("name", text(a[0]));
        m.put("minutes", minutes);
        m.put("image", a.length > 2 ? text(a[2]) : "");
        m.put("servings", a.length > 3
                ? (long) num(clamp(a[3], 1, 24)) : 2L);
        m.put("level", a.length > 4 ? text(a[4]) : "سهلة");
        m.put("favorite", false);
        m.put("__cb", cb[0]);
        LinearLayout dyn = dynamic(box, m);
        m.put("__redraw", (Runnable) () -> {
            dyn.removeAllViews();
            Context c = dyn.getContext();
            imageInto(dyn, m, "image", "name");
            LinearLayout line = row(c);
            LinearLayout texts = new LinearLayout(c);
            texts.setOrientation(LinearLayout.VERTICAL);
            texts.addView(label(c, text(m.get("name")), 16f,
                    SahlUI.TEXT, true));
            texts.addView(label(c, text(m.get("minutes")) + " دقيقة"
                    + "  ·  " + text(m.get("servings")) + " حصص"
                    + "  ·  " + text(m.get("level")), 13f,
                    SahlUI.TEXT_DIM, false));
            line.addView(texts, weight());
            boolean favorite = Boolean.TRUE.equals(m.get("favorite"));
            TextView heart = pill(c,
                    favorite ? "في المفضلة" : "مفضلة", favorite);
            heart.setOnClickListener(v -> toggleRecipeFavorite(box));
            line.addView(heart);
            dyn.addView(line, SahlUI.lp(dyn, 8));
            LinearLayout actions = row(c);
            TextView minus = pill(c, "حصة أقل", false);
            minus.setOnClickListener(v -> setGlassRecipeServings(box,
                    (long) num(m.get("servings")) - 1));
            TextView plus = pill(c, "حصة أكتر", true);
            plus.setOnClickListener(v -> setGlassRecipeServings(box,
                    (long) num(m.get("servings")) + 1));
            actions.addView(minus, weight());
            LinearLayout.LayoutParams lp = weight();
            lp.setMarginStart(dp(c, 8));
            actions.addView(plus, lp);
            dyn.addView(actions, SahlUI.lp(dyn, 8));
        });
        redraw(m);
        return box;
    }
    public static Object glassRecipeValue(Object view) {
        return recipeValue(handle(view, "بطاقة_وصفة_زجاجية",
                                  "قيمة_وصفة_زجاجية"));
    }
    public static Object toggleRecipeFavorite(Object view) {
        Map<String, Object> m = handle(view, "بطاقة_وصفة_زجاجية",
                                       "بدل_مفضلة_وصفة");
        boolean next = !Boolean.TRUE.equals(m.get("favorite"));
        m.put("favorite", next);
        redraw(m);
        fire(m, next);
        return next;
    }
    public static Object setGlassRecipeServings(Object view, Object value) {
        Map<String, Object> m = handle(view, "بطاقة_وصفة_زجاجية",
                                       "عين_حصص_وصفة_زجاجية");
        long servings = (long) num(clamp(value, 1, 24));
        if (!Long.valueOf(servings).equals(m.get("servings"))) {
            m.put("servings", servings);
            redraw(m);
            fire(m, recipeValue(m));
        }
        return recipeValue(m);
    }

    private static Map<String, Object> hotelValue(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("سعر_ليلة", m.get("price"));
        out.put("صورة", m.get("image"));
        out.put("ليالي", m.get("nights"));
        out.put("نجوم", m.get("stars"));
        out.put("إجمالي", norm(num(m.get("price"))
                * num(m.get("nights"))));
        return out;
    }
    public static Object glassHotelCard(ViewGroup parent,
                                        Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 2, 5, "بطاقة_فندق_زجاجية");
        double price = num(a[1]);
        if (price < 0) throw new RuntimeException(
                "سعر الليلة ماينفعش يكون سالباً");
        LinearLayout box = card(parent, true);
        Map<String, Object> m = state(box);
        m.put("__uis", "بطاقة_فندق_زجاجية");
        m.put("name", text(a[0]));
        m.put("price", norm(price));
        m.put("image", a.length > 2 ? text(a[2]) : "");
        m.put("nights", a.length > 3
                ? (long) num(clamp(a[3], 1, 60)) : 1L);
        m.put("stars", a.length > 4 ? clamp(a[4], 0, 5) : 0L);
        m.put("__cb", cb[0]);
        LinearLayout dyn = dynamic(box, m);
        m.put("__redraw", (Runnable) () -> {
            dyn.removeAllViews();
            Context c = dyn.getContext();
            imageInto(dyn, m, "image", "name");
            dyn.addView(label(c, text(m.get("name")), 16f,
                    SahlUI.TEXT, true));
            dyn.addView(label(c, text(m.get("price"))
                    + " ج.م لليلة  ·  " + text(m.get("nights"))
                    + " ليالي  ·  نجوم " + text(m.get("stars"))
                    + " من 5", 13f, SahlUI.TEXT_DIM, false));
            dyn.addView(label(c, "الإجمالي "
                    + text(hotelValue(m).get("إجمالي")) + " ج.م",
                    15f, SahlUI.ACCENT, true), SahlUI.lp(dyn, 6));
            LinearLayout actions = row(c);
            TextView minus = pill(c, "ليلة أقل", false);
            minus.setOnClickListener(v -> setHotelNights(box,
                    (long) num(m.get("nights")) - 1));
            TextView plus = pill(c, "ليلة أكتر", true);
            plus.setOnClickListener(v -> setHotelNights(box,
                    (long) num(m.get("nights")) + 1));
            actions.addView(minus, weight());
            LinearLayout.LayoutParams lp = weight();
            lp.setMarginStart(dp(c, 8));
            actions.addView(plus, lp);
            dyn.addView(actions, SahlUI.lp(dyn, 8));
        });
        redraw(m);
        return box;
    }
    public static Object glassHotelValue(Object view) {
        return hotelValue(handle(view, "بطاقة_فندق_زجاجية",
                                 "قيمة_فندق_زجاجي"));
    }
    public static Object setHotelNights(Object view, Object value) {
        Map<String, Object> m = handle(view, "بطاقة_فندق_زجاجية",
                                       "عين_ليالي_فندق");
        long nights = (long) num(clamp(value, 1, 60));
        if (!Long.valueOf(nights).equals(m.get("nights"))) {
            m.put("nights", nights);
            redraw(m);
            fire(m, hotelValue(m));
        }
        return hotelValue(m);
    }
    public static Object glassHotelTotal(Object view) {
        return hotelValue(handle(view, "بطاقة_فندق_زجاجية",
                                 "إجمالي_فندق_زجاجي")).get("إجمالي");
    }

    private static Map<String, Object> courseValue(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("دروس", m.get("total"));
        out.put("منجز", m.get("done"));
        out.put("صورة", m.get("image"));
        out.put("نسبة", round1(num(m.get("done"))
                / num(m.get("total")) * 100));
        return out;
    }
    public static Object glassCourseCard(ViewGroup parent,
                                         Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 2, 4, "بطاقة_دورة_زجاجية");
        long total = (long) num(a[1]);
        if (total <= 0) throw new RuntimeException(
                "عدد دروس الدورة لازم يكون موجباً");
        LinearLayout box = card(parent, true);
        Map<String, Object> m = state(box);
        m.put("__uis", "بطاقة_دورة_زجاجية");
        m.put("name", text(a[0]));
        m.put("total", total);
        m.put("done", a.length > 2
                ? (long) num(clamp(a[2], 0, total)) : 0L);
        m.put("image", a.length > 3 ? text(a[3]) : "");
        m.put("__cb", cb[0]);
        LinearLayout dyn = dynamic(box, m);
        m.put("__redraw", (Runnable) () -> {
            dyn.removeAllViews();
            Context c = dyn.getContext();
            imageInto(dyn, m, "image", "name");
            dyn.addView(label(c, text(m.get("name")), 16f,
                    SahlUI.TEXT, true));
            dyn.addView(label(c, "أنجزت " + text(m.get("done"))
                    + " من " + text(m.get("total")) + " درس  ·  "
                    + text(courseValue(m).get("نسبة")) + "%", 13f,
                    SahlUI.TEXT_DIM, false));
            LinearLayout track = new LinearLayout(c);
            track.setOrientation(LinearLayout.HORIZONTAL);
            track.setBackground(bg(c, 0xFFDCEBE2, 999));
            View fill = new View(c);
            fill.setBackground(bg(c, SahlUI.ACCENT, 999));
            float fraction = (float) (num(m.get("done"))
                    / num(m.get("total")));
            track.addView(fill, new LinearLayout.LayoutParams(
                    0, dp(c, 10), Math.max(0.02f, fraction)));
            track.addView(new View(c), new LinearLayout.LayoutParams(
                    0, dp(c, 10), Math.max(0.02f, 1 - fraction)));
            dyn.addView(track, SahlUI.lp(dyn, 8));
            TextView next = pill(c,
                    num(m.get("done")) >= num(m.get("total"))
                            ? "الدورة خلصت" : "أكمل الدرس الجاي",
                    true);
            next.setOnClickListener(v -> completeCourseLesson(box));
            dyn.addView(next, SahlUI.lp(dyn, 8));
        });
        redraw(m);
        return box;
    }
    public static Object glassCourseValue(Object view) {
        return courseValue(handle(view, "بطاقة_دورة_زجاجية",
                                  "قيمة_دورة_زجاجية"));
    }
    public static Object completeCourseLesson(Object view) {
        Map<String, Object> m = handle(view, "بطاقة_دورة_زجاجية",
                                       "أكمل_درس_دورة");
        long done = (long) num(m.get("done"));
        if (done < (long) num(m.get("total"))) {
            m.put("done", done + 1);
            redraw(m);
            fire(m, courseValue(m));
        }
        return courseValue(m);
    }
    public static Object glassCoursePercent(Object view) {
        return courseValue(handle(view, "بطاقة_دورة_زجاجية",
                                  "نسبة_دورة_زجاجية")).get("نسبة");
    }

    private static Map<String, Object> walletValue(
            Map<String, Object> m) {
        boolean hidden = Boolean.TRUE.equals(m.get("hidden"));
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("اسم", m.get("name"));
        out.put("رصيد", m.get("balance"));
        out.put("عملة", m.get("currency"));
        out.put("مخفي", hidden);
        out.put("عرض", hidden ? "••••"
                : text(m.get("balance")) + " " + text(m.get("currency")));
        return out;
    }
    public static Object glassWalletCard(ViewGroup parent,
                                         Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 2, 3, "بطاقة_محفظة_زجاجية");
        LinearLayout box = card(parent, true);
        Map<String, Object> m = state(box);
        m.put("__uis", "بطاقة_محفظة_زجاجية");
        m.put("name", text(a[0]));
        m.put("balance", norm(num(a[1])));
        m.put("currency", a.length > 2 ? text(a[2]) : "ج.م");
        m.put("hidden", false);
        m.put("__cb", cb[0]);
        LinearLayout dyn = dynamic(box, m);
        m.put("__redraw", (Runnable) () -> {
            dyn.removeAllViews();
            Context c = dyn.getContext();
            LinearLayout line = row(c);
            line.addView(icon(c, "security", 22, SahlUI.ACCENT));
            TextView title = label(c, text(m.get("name")), 15f,
                    SahlUI.TEXT, true);
            LinearLayout.LayoutParams lp = weight();
            lp.setMarginStart(dp(c, 8));
            line.addView(title, lp);
            boolean hidden = Boolean.TRUE.equals(m.get("hidden"));
            TextView toggle = pill(c,
                    hidden ? "إظهار" : "إخفاء", hidden);
            toggle.setOnClickListener(v -> toggleWalletHidden(box));
            line.addView(toggle);
            dyn.addView(line, SahlUI.lp(dyn, 4));
            dyn.addView(label(c, text(walletValue(m).get("عرض")),
                    24f, SahlUI.TEXT, true), SahlUI.lp(dyn, 8));
            dyn.addView(label(c, "رصيد محلي من بيانات معطاة",
                    12.5f, SahlUI.TEXT_DIM, false));
        });
        redraw(m);
        return box;
    }
    public static Object glassWalletValue(Object view) {
        return walletValue(handle(view, "بطاقة_محفظة_زجاجية",
                                  "قيمة_محفظة_زجاجية"));
    }
    public static Object toggleWalletHidden(Object view) {
        Map<String, Object> m = handle(view, "بطاقة_محفظة_زجاجية",
                                       "بدل_إخفاء_رصيد");
        boolean next = !Boolean.TRUE.equals(m.get("hidden"));
        m.put("hidden", next);
        redraw(m);
        fire(m, next);
        return next;
    }
    public static Object glassWalletMove(Object view, Object deltaRaw) {
        Map<String, Object> m = handle(view, "بطاقة_محفظة_زجاجية",
                                       "حركة_محفظة_زجاجية");
        double delta = num(deltaRaw);
        if (delta != 0) {
            m.put("balance", norm(num(m.get("balance")) + delta));
            redraw(m);
            fire(m, walletValue(m));
        }
        return walletValue(m);
    }

    private static Map<String, Object> flightValue(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("مسار", m.get("route"));
        out.put("شركة", m.get("airline"));
        out.put("إقلاع", m.get("depart"));
        out.put("وصول", m.get("arrive"));
        out.put("دقائق", m.get("minutes"));
        out.put("مقعد", m.get("seat"));
        out.put("صورة", m.get("image"));
        return out;
    }
    public static Object glassFlightCard(ViewGroup parent,
                                         Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 4, 6, "بطاقة_رحلة_زجاجية");
        long minutes = (long) num(flightDurationMinutes(a[2], a[3]));
        if (minutes < 0) throw new RuntimeException(
                "بطاقة_رحلة_زجاجية وقت بصيغة HH:MM");
        LinearLayout box = card(parent, true);
        Map<String, Object> m = state(box);
        m.put("__uis", "بطاقة_رحلة_زجاجية");
        m.put("route", text(a[0]));
        m.put("airline", text(a[1]));
        m.put("depart", text(a[2]));
        m.put("arrive", text(a[3]));
        m.put("minutes", minutes);
        m.put("seat", a.length > 4 ? text(a[4]) : "");
        m.put("image", a.length > 5 ? text(a[5]) : "");
        m.put("__cb", cb[0]);
        LinearLayout dyn = dynamic(box, m);
        m.put("__redraw", (Runnable) () -> {
            dyn.removeAllViews();
            Context c = dyn.getContext();
            imageInto(dyn, m, "image", "route");
            LinearLayout line = row(c);
            line.addView(icon(c, "rocket_launch", 22, SahlUI.ACCENT));
            LinearLayout texts = new LinearLayout(c);
            texts.setOrientation(LinearLayout.VERTICAL);
            texts.addView(label(c, text(m.get("route")), 16f,
                    SahlUI.TEXT, true));
            texts.addView(label(c, text(m.get("airline")), 13f,
                    SahlUI.TEXT_DIM, false));
            LinearLayout.LayoutParams lp = weight();
            lp.setMarginStart(dp(c, 8));
            line.addView(texts, lp);
            dyn.addView(line, SahlUI.lp(dyn, 4));
            dyn.addView(label(c, "إقلاع " + text(m.get("depart"))
                    + "  ·  وصول " + text(m.get("arrive"))
                    + "  ·  " + text(m.get("minutes")) + " دقيقة"
                    + (text(m.get("seat")).isEmpty() ? ""
                            : "  ·  مقعد " + text(m.get("seat"))),
                    13.5f, SahlUI.TEXT, false), SahlUI.lp(dyn, 8));
        });
        redraw(m);
        return box;
    }
    public static Object glassFlightValue(Object view) {
        return flightValue(handle(view, "بطاقة_رحلة_زجاجية",
                                  "قيمة_رحلة_زجاجية"));
    }
    public static Object glassFlightMinutes(Object view) {
        return flightValue(handle(view, "بطاقة_رحلة_زجاجية",
                                  "مدة_رحلة_زجاجية")).get("دقائق");
    }
    public static Object setFlightSeat(Object view, Object value) {
        Map<String, Object> m = handle(view, "بطاقة_رحلة_زجاجية",
                                       "عين_مقعد_رحلة");
        String seat = text(value).trim().toUpperCase();
        if (!seat.equals(m.get("seat"))) {
            m.put("seat", seat);
            redraw(m);
            fire(m, flightValue(m));
        }
        return flightValue(m);
    }

    private static Map<String, Object> orderValue(
            Map<String, Object> m) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("رمز", m.get("code"));
        out.put("إجمالي", m.get("total"));
        out.put("حالة", m.get("status"));
        out.put("أصناف", m.get("items"));
        out.put("نسبة", orderProgress(m.get("status")));
        return out;
    }
    public static Object glassOrderCard(ViewGroup parent,
                                        Object... args) {
        Object[] cb = new Object[1];
        Object[] a = splitCb(args, cb);
        arity(a, 2, 4, "بطاقة_طلب_زجاجية");
        double total = num(a[1]);
        if (total < 0) throw new RuntimeException(
                "إجمالي الطلب ماينفعش يكون سالباً");
        String status = a.length > 2 ? text(a[2]) : ORDER_STATUSES[0];
        if (num(orderProgress(status)) < 0)
            throw new RuntimeException(
                    "بطاقة_طلب_زجاجية حالة مش معروفة «" + status + "»");
        LinearLayout box = card(parent, true);
        Map<String, Object> m = state(box);
        m.put("__uis", "بطاقة_طلب_زجاجية");
        m.put("code", text(a[0]));
        m.put("total", norm(total));
        m.put("status", status);
        m.put("items", a.length > 3
                ? (long) num(clamp(a[3], 0, 999)) : 0L);
        m.put("__cb", cb[0]);
        LinearLayout dyn = dynamic(box, m);
        m.put("__redraw", (Runnable) () -> {
            dyn.removeAllViews();
            Context c = dyn.getContext();
            dyn.addView(label(c, "طلب " + text(m.get("code")), 16f,
                    SahlUI.TEXT, true));
            dyn.addView(label(c, text(m.get("items")) + " أصناف  ·  "
                    + text(m.get("total")) + " ج.م  ·  "
                    + text(m.get("status")), 13f,
                    SahlUI.TEXT_DIM, false));
            LinearLayout steps = row(c);
            int current = Arrays.asList(ORDER_STATUSES)
                    .indexOf(text(m.get("status")));
            for (int i = 0; i < ORDER_STATUSES.length; i++) {
                TextView step = pill(c, ORDER_STATUSES[i],
                        i <= current);
                step.setTextSize(11.5f * SahlUI.FONT_SCALE);
                LinearLayout.LayoutParams lp = weight();
                lp.setMarginEnd(dp(c, 5));
                steps.addView(step, lp);
            }
            dyn.addView(steps, SahlUI.lp(dyn, 10));
            TextView next = pill(c, current >= ORDER_STATUSES.length - 1
                    ? "الطلب اتسلم" : "قدم الحالة", true);
            next.setOnClickListener(v -> advanceOrderStatus(box));
            dyn.addView(next, SahlUI.lp(dyn, 8));
        });
        redraw(m);
        return box;
    }
    public static Object glassOrderValue(Object view) {
        return orderValue(handle(view, "بطاقة_طلب_زجاجية",
                                 "قيمة_طلب_زجاجي"));
    }
    public static Object advanceOrderStatus(Object view) {
        Map<String, Object> m = handle(view, "بطاقة_طلب_زجاجية",
                                       "قدم_حالة_طلب");
        int idx = Arrays.asList(ORDER_STATUSES)
                .indexOf(text(m.get("status")));
        if (idx < ORDER_STATUSES.length - 1) {
            m.put("status", ORDER_STATUSES[idx + 1]);
            redraw(m);
            fire(m, orderValue(m));
        }
        return orderValue(m);
    }
    public static Object glassOrderPercent(Object view) {
        return orderValue(handle(view, "بطاقة_طلب_زجاجية",
                                 "نسبة_طلب_زجاجي")).get("نسبة");
    }
}
