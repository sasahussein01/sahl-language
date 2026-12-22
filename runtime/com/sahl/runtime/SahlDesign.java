package com.sahl.runtime;

import android.app.Activity;
import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import android.widget.GridLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;

import java.io.InputStream;
import java.util.List;
import java.util.Map;

/**
 * محرك تصميم سهل المخصص: أي تصميم قابل للتنفيذ من كود سهل —
 * توكنز، تخطيطات (مرن/شبكة/مطلق)، أشكال وتدرجات وزجاج وظلال،
 * خطوط وصور وأيقونات من مجلدات المشروع (assets/fonts|images|icons)،
 * تخصيص أي مكوّن، مجموعات إعدادات، ومنتقي خيارات/نموذج.
 */
public final class SahlDesign {
    private SahlDesign() {}

    private static int dp(Context c, float v) { return SahlUI.dp(c, v); }
    private static int color(Object v, int fallback) {
        if (v == null) return fallback;
        try { return Color.parseColor(SahlRT.text(v)); }
        catch (Exception e) { return fallback; }
    }
    private static float num(Object v, float fallback) {
        return v instanceof Number ? (float) SahlRT.num(v) : fallback;
    }

    // ---------- خطوط من assets/fonts ----------
    /** خط_مخصص("fonts/kufi.ttf") أو ("kufi") — يحمّل خط المشروع ويطبقه. */
    public static Object loadFont(Object path) {
        Activity a = SahlRT.activity;
        if (a == null) return path;
        String p = SahlRT.text(path);
        String[] tries = p.contains("/") ? new String[]{p}
                : new String[]{"fonts/" + p + ".ttf", "fonts/" + p + ".otf", p};
        for (String t : tries) {
            try {
                SahlUI.FONT = Typeface.createFromAsset(a.getAssets(), t);
                String boldPath = t.replace(".ttf", "-semibold.ttf")
                        .replace(".otf", "-semibold.otf");
                try { SahlUI.FONT_BOLD = Typeface.createFromAsset(a.getAssets(), boldPath); }
                catch (Exception ignored) { SahlUI.FONT_BOLD = null; }
                return t;
            } catch (Exception ignored) { }
        }
        return "";
    }

    /** نوع_خط("عريض"|"عادي"|"افتراضي") */
    public static Object fontStyle(Object style) {
        String s = SahlRT.text(style);
        if (s.equals("افتراضي") || s.equals("default")) { SahlUI.FONT = null; SahlUI.FONT_BOLD = null; }
        return s;
    }

    // ---------- صور وأيقونات من assets ----------
    private static Bitmap assetBitmap(String path) {
        Activity a = SahlRT.activity;
        if (a == null) return null;
        String[] tries = path.contains("/") ? new String[]{path}
                : new String[]{"images/" + path, "icons/" + path, path};
        for (String t : tries) {
            try (InputStream in = a.getAssets().open(t)) {
                Bitmap b = BitmapFactory.decodeStream(in);
                if (b != null) return b;
            } catch (Exception ignored) { }
        }
        return null;
    }

    /** صورة("images/hero.png", 180) — صورة من مجلد المشروع بحواف مستديرة. */
    public static ImageView image(ViewGroup parent, Object path, Object heightDp) {
        Context c = parent.getContext();
        ImageView v = new ImageView(c);
        Bitmap b = assetBitmap(SahlRT.text(path));
        if (b != null) v.setImageBitmap(b);
        v.setScaleType(ImageView.ScaleType.CENTER_CROP);
        GradientDrawable clip = SahlUI.rounded(SahlUI.SURFACE_HIGH, SahlUI.RADIUS, c);
        v.setBackground(clip);
        v.setClipToOutline(true);
        LinearLayout.LayoutParams p = SahlUI.lp(parent, 12);
        p.height = dp(c, num(heightDp, 180));
        parent.addView(v, p);
        SahlUI.enter(v, parent.getChildCount());
        return v;
    }

    /** ايقونة_ملف("icons/star.png", 28) — أيقونة PNG من مجلد icons. */
    public static ImageView iconFile(ViewGroup parent, Object path, Object sizeDp) {
        Context c = parent.getContext();
        ImageView v = new ImageView(c);
        Bitmap b = assetBitmap(SahlRT.text(path));
        if (b != null) v.setImageBitmap(b);
        int s = dp(c, num(sizeDp, 28));
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(s, s);
        p.topMargin = dp(c, 10);
        parent.addView(v, p);
        return v;
    }

    // ---------- حاويات تصميم (كتل في اللغة) ----------
    /** مجموعة "عنوان" { ... }: بطاقة إعدادات مجمعة بعنوان صغير. */
    public static LinearLayout group(ViewGroup parent, Object title) {
        Context c = parent.getContext();
        if (title != null && !SahlRT.text(title).isEmpty()) {
            TextView t = new TextView(c);
            t.setText(SahlRT.text(title));
            t.setTextSize(12);
            t.setTypeface(SahlUI.font(true));
            t.setTextColor(SahlUI.TEXT_DIM);
            LinearLayout.LayoutParams tp = SahlUI.lp(parent, 22);
            tp.setMarginStart(dp(c, 6));
            parent.addView(t, tp);
        }
        LinearLayout box = new LinearLayout(c);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(dp(c, 4), dp(c, 4), dp(c, 4), dp(c, 4));
        GradientDrawable bg = SahlUI.rounded(SahlUI.SURFACE, SahlUI.RADIUS, c);
        bg.setStroke(dp(c, 1), SahlUI.OUTLINE);
        box.setBackground(bg);
        parent.addView(box, SahlUI.lp(parent, 8));
        SahlUI.enter(box, parent.getChildCount());
        return box;
    }

    /** زجاجية { ... }: بطاقة زجاجية شفافة بحدود ناعمة وظل. */
    public static LinearLayout glass(ViewGroup parent) {
        Context c = parent.getContext();
        LinearLayout box = new LinearLayout(c);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(dp(c, 20), dp(c, 16), dp(c, 20), dp(c, 20));
        int translucent = Color.argb(150, Color.red(SahlUI.SURFACE),
                Color.green(SahlUI.SURFACE), Color.blue(SahlUI.SURFACE));
        GradientDrawable bg = SahlUI.rounded(translucent, SahlUI.RADIUS + 6, c);
        bg.setStroke(dp(c, 1), Color.argb(90, Color.red(SahlUI.TEXT),
                Color.green(SahlUI.TEXT), Color.blue(SahlUI.TEXT)));
        box.setBackground(bg);
        box.setElevation(dp(c, 8));
        parent.addView(box, SahlUI.lp(parent, 16));
        SahlUI.enter(box, parent.getChildCount());
        return box;
    }

    /** متدرجة { ... }: بطاقة بتدرج لوني من توكنز التدرج. */
    public static LinearLayout gradientCard(ViewGroup parent) {
        Context c = parent.getContext();
        LinearLayout box = new LinearLayout(c);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(dp(c, 22), dp(c, 18), dp(c, 22), dp(c, 22));
        GradientDrawable bg = new GradientDrawable(
                GradientDrawable.Orientation.TL_BR,
                new int[]{SahlUI.GRAD_A, SahlUI.GRAD_B});
        bg.setCornerRadius(dp(c, SahlUI.RADIUS + 6));
        box.setBackground(bg);
        box.setElevation(dp(c, 6));
        parent.addView(box, SahlUI.lp(parent, 16));
        SahlUI.enter(box, parent.getChildCount());
        return box;
    }

    // ---------- تخطيطات ----------
    /** شبكة(2) { ... } عبر دالة: حاوية GridLayout بعدد أعمدة. */
    public static GridLayout grid(ViewGroup parent, Object columns) {
        Context c = parent.getContext();
        GridLayout g = new GridLayout(c);
        g.setColumnCount(Math.max(1, (int) num(columns, 2)));
        g.setAlignmentMode(GridLayout.ALIGN_BOUNDS);
        parent.addView(g, SahlUI.lp(parent, 10));
        return g;
    }

    /** مطلق { } عبر دالة: حاوية FrameLayout للوضع الحر. */
    public static FrameLayout absolute(ViewGroup parent, Object heightDp) {
        Context c = parent.getContext();
        FrameLayout f = new FrameLayout(c);
        LinearLayout.LayoutParams p = SahlUI.lp(parent, 10);
        p.height = dp(c, num(heightDp, 220));
        parent.addView(f, p);
        return f;
    }

    /** وضع_مطلق(عنصر, x, y, عرض, ارتفاع) داخل حاوية مطلقة. */
    public static Object placeAbsolute(Object view, Object x, Object y,
                                       Object w, Object h) {
        if (!(view instanceof View)) return view;
        View v = (View) view;
        Context c = v.getContext();
        FrameLayout.LayoutParams p = new FrameLayout.LayoutParams(
                w instanceof Number && SahlRT.num(w) > 0 ? dp(c, num(w, 0))
                        : ViewGroup.LayoutParams.WRAP_CONTENT,
                h instanceof Number && SahlRT.num(h) > 0 ? dp(c, num(h, 0))
                        : ViewGroup.LayoutParams.WRAP_CONTENT);
        p.leftMargin = dp(c, num(x, 0));
        p.topMargin = dp(c, num(y, 0));
        v.setLayoutParams(p);
        return view;
    }

    /** وزن(عنصر, 2): وزن مرن داخل صف/عمود (flex). */
    public static Object weight(Object view, Object w) {
        if (!(view instanceof View)) return view;
        View v = (View) view;
        ViewGroup.LayoutParams old = v.getLayoutParams();
        LinearLayout.LayoutParams p = old instanceof LinearLayout.LayoutParams
                ? (LinearLayout.LayoutParams) old
                : new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT);
        p.width = 0;
        p.weight = num(w, 1);
        v.setLayoutParams(p);
        return view;
    }

    // ---------- أشكال ----------
    /** شكل("دائرة"|"كبسولة"|"حلقة"|"مستدير", حجم, لون) */
    public static View shape(ViewGroup parent, Object kind, Object sizeDp, Object colorValue) {
        Context c = parent.getContext();
        View v = new View(c);
        String k = SahlRT.text(kind);
        int col = color(colorValue, SahlUI.ACCENT);
        GradientDrawable bg;
        if (k.equals("تدرج") || k.equals("gradient")) {
            bg = new GradientDrawable(GradientDrawable.Orientation.TL_BR,
                    new int[]{SahlUI.GRAD_A, SahlUI.GRAD_B});
            bg.setCornerRadius(dp(c, 999));
        } else {
            bg = new GradientDrawable();
            if (k.equals("حلقة") || k.equals("ring")) {
                bg.setColor(Color.TRANSPARENT);
                bg.setStroke(dp(c, 5), col);
            } else {
                bg.setColor(col);
            }
            bg.setCornerRadius(dp(c, k.equals("مستدير") ? SahlUI.RADIUS : 999));
        }
        v.setBackground(bg);
        v.setElevation(dp(c, 4));
        int s = dp(c, num(sizeDp, 56));
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(
                k.equals("كبسولة") ? s * 2 : s, s);
        p.topMargin = dp(c, 12);
        p.gravity = Gravity.CENTER_HORIZONTAL;
        parent.addView(v, p);
        SahlUI.enter(v, parent.getChildCount());
        return v;
    }

    /** شعار_متدرج("ن"): مربع مستدير متدرج بحرف/رمز — هوية بصرية أصلية. */
    public static TextView logoMark(ViewGroup parent, Object letter, Object sizeDp) {
        Context c = parent.getContext();
        TextView t = new TextView(c);
        t.setText(SahlRT.text(letter));
        t.setTextColor(Color.WHITE);
        t.setTypeface(SahlUI.font(true));
        t.setGravity(Gravity.CENTER);
        float size = num(sizeDp, 64);
        t.setTextSize(size * 0.42f);
        GradientDrawable bg = new GradientDrawable(
                GradientDrawable.Orientation.TL_BR,
                new int[]{SahlUI.GRAD_A, SahlUI.GRAD_B});
        bg.setCornerRadius(dp(c, size * 0.30f));
        t.setBackground(bg);
        t.setElevation(dp(c, 2));
        int s = dp(c, size);
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(s, s);
        p.topMargin = dp(c, 14);
        p.gravity = Gravity.CENTER_HORIZONTAL;
        parent.addView(t, p);
        SahlUI.enter(t, parent.getChildCount());
        return t;
    }

    // ---------- تخصيص أي مكوّن ----------
    /**
     * خصص(عنصر, {"خلفية": "#111", "نص": "#fff", "حواف": 32, "ظل": 8,
     * "شفافية": 0.9, "حشوة": 16, "حجم_خط": 18, "عريض": صح})
     */
    public static Object style(Object view, Object spec) {
        if (!(view instanceof View) || !(spec instanceof Map)) return view;
        View v = (View) view;
        Context c = v.getContext();
        Map<?, ?> m = (Map<?, ?>) spec;
        Object bg = first(m, "خلفية", "background", "لون");
        Object fg = first(m, "نص", "color", "لون_نص");
        Object radius = first(m, "حواف", "radius");
        if (bg != null) {
            GradientDrawable g = SahlUI.rounded(color(bg, SahlUI.SURFACE),
                    num(radius, SahlUI.RADIUS), c);
            Object stroke = first(m, "حدود", "stroke");
            if (stroke != null) g.setStroke(dp(c, 1), color(stroke, SahlUI.OUTLINE));
            v.setBackground(g);
        } else if (radius != null && v.getBackground() instanceof GradientDrawable) {
            ((GradientDrawable) v.getBackground()).setCornerRadius(dp(c, num(radius, 20)));
        }
        if (v instanceof TextView) {
            TextView t = (TextView) v;
            if (fg != null) t.setTextColor(color(fg, SahlUI.TEXT));
            Object fs = first(m, "حجم_خط", "font_size");
            if (fs != null) t.setTextSize(num(fs, 16));
            Object bold = first(m, "عريض", "bold");
            if (bold != null) t.setTypeface(SahlUI.font(SahlRT.truthy(bold)));
            Object align = first(m, "محاذاة", "align");
            if (align != null) {
                String a = SahlRT.text(align);
                t.setGravity(a.equals("وسط") ? Gravity.CENTER
                        : a.equals("يسار") ? Gravity.START : Gravity.END);
            }
        }
        Object shadow = first(m, "ظل", "shadow", "elevation");
        if (shadow != null) v.setElevation(dp(c, num(shadow, 4)));
        Object alpha = first(m, "شفافية", "alpha");
        if (alpha != null) v.setAlpha(Math.max(0f, Math.min(1f, num(alpha, 1))));
        Object pad = first(m, "حشوة", "padding");
        if (pad != null) {
            int p = dp(c, num(pad, 12));
            v.setPadding(p, p, p, p);
        }
        Object w = first(m, "عرض", "width");
        Object h = first(m, "ارتفاع", "height");
        if (w != null || h != null) {
            ViewGroup.LayoutParams p = v.getLayoutParams();
            if (p != null) {
                if (w != null) p.width = dp(c, num(w, 0));
                if (h != null) p.height = dp(c, num(h, 0));
                v.setLayoutParams(p);
            }
        }
        return view;
    }

    private static Object first(Map<?, ?> m, String... keys) {
        for (String k : keys) if (m.containsKey(k)) return m.get(k);
        return null;
    }

    // ---------- صفوف إعدادات مجمعة ----------
    /** صف_اعداد(مجموعة, "المظهر", "dark_mode", "داكن", دالة) */
    public static View settingRow(Object group, Object label, Object icon,
                                  Object value, final Object onClick) {
        if (!(group instanceof ViewGroup)) return null;
        ViewGroup parent = (ViewGroup) group;
        Context c = parent.getContext();
        LinearLayout row = new LinearLayout(c);
        row.setOrientation(LinearLayout.HORIZONTAL);
        row.setGravity(Gravity.CENTER_VERTICAL);
        row.setPadding(dp(c, 14), dp(c, 13), dp(c, 14), dp(c, 13));
        row.setBackground(SahlUI.rounded(SahlUI.SURFACE, 16, c));
        if (icon != null && SahlIcons.PATHS.containsKey(SahlRT.text(icon))) {
            SahlUI.IconView iv = new SahlUI.IconView(c, SahlRT.text(icon), SahlUI.TEXT);
            int s = dp(c, 22);
            LinearLayout.LayoutParams ip = new LinearLayout.LayoutParams(s, s);
            ip.setMarginEnd(dp(c, 14));
            row.addView(iv, ip);
        }
        TextView t = new TextView(c);
        t.setText(SahlRT.text(label));
        t.setTextSize(15);
        t.setTextColor(SahlUI.TEXT);
        t.setTypeface(SahlUI.font(false));
        row.addView(t, new LinearLayout.LayoutParams(
                0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        if (value != null && !SahlRT.text(value).isEmpty()) {
            TextView v = new TextView(c);
            v.setText(SahlRT.text(value));
            v.setTextSize(13);
            v.setTypeface(SahlUI.font(false));
            v.setTextColor(SahlUI.TEXT_DIM);
            row.addView(v);
        }
        if (SahlIcons.PATHS.containsKey("chevron_left")) {
            SahlUI.IconView chev = new SahlUI.IconView(c, "chevron_left", SahlUI.TEXT_DIM);
            int s = dp(c, 22);
            LinearLayout.LayoutParams cp = new LinearLayout.LayoutParams(s, s);
            cp.setMarginStart(dp(c, 6));
            row.addView(chev, cp);
        }
        if (onClick != null) row.setOnClickListener(v -> {
            try { SahlRT.callFn(onClick); } catch (Throwable ignored) { }
        });
        parent.addView(row, SahlUI.lp(parent, 2));
        return row;
    }

    /** صف_مفتاح(مجموعة, "الاهتزاز", "vibration", صح, دالة(قيمة)) */
    public static View settingToggle(Object group, Object label, Object icon,
                                     Object initial, final Object onChange) {
        if (!(group instanceof ViewGroup)) return null;
        ViewGroup parent = (ViewGroup) group;
        Context c = parent.getContext();
        LinearLayout row = new LinearLayout(c);
        row.setOrientation(LinearLayout.HORIZONTAL);
        row.setGravity(Gravity.CENTER_VERTICAL);
        row.setPadding(dp(c, 14), dp(c, 10), dp(c, 14), dp(c, 10));
        if (icon != null && SahlIcons.PATHS.containsKey(SahlRT.text(icon))) {
            SahlUI.IconView iv = new SahlUI.IconView(c, SahlRT.text(icon), SahlUI.TEXT);
            int s = dp(c, 22);
            LinearLayout.LayoutParams ip = new LinearLayout.LayoutParams(s, s);
            ip.setMarginEnd(dp(c, 14));
            row.addView(iv, ip);
        }
        TextView t = new TextView(c);
        t.setText(SahlRT.text(label));
        t.setTextSize(15);
        t.setTypeface(SahlUI.font(false));
        t.setTextColor(SahlUI.TEXT);
        row.addView(t, new LinearLayout.LayoutParams(
                0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        android.widget.Switch sw = new android.widget.Switch(c);
        sw.setChecked(SahlRT.truthy(initial));
        sw.setOnCheckedChangeListener((b, checked) -> {
            if (onChange != null) {
                try { SahlRT.callFn(onChange, checked); } catch (Throwable ignored) { }
            }
        });
        row.addView(sw);
        parent.addView(row, SahlUI.lp(parent, 2));
        return row;
    }

    // ---------- منتقي خيارات / نموذج (ورقة سفلية) ----------
    /**
     * منتقي_خيارات("اختر النموذج", ["نور سريع|ردود فورية|مجاني", ...],
     *              "نور سريع", دالة(الاسم) { ... })
     */
    public static Object optionPicker(Object title, Object options,
                                      Object selected, final Object onPick) {
        Activity a = SahlRT.activity;
        if (a == null || !(options instanceof List)) return null;
        a.runOnUiThread(() -> {
            android.app.Dialog d = new android.app.Dialog(a);
            LinearLayout box = new LinearLayout(a);
            box.setOrientation(LinearLayout.VERTICAL);
            box.setPadding(dp(a, 20), dp(a, 12), dp(a, 20), dp(a, 28));
            GradientDrawable bg = new GradientDrawable();
            bg.setColor(SahlUI.SURFACE);
            bg.setCornerRadii(new float[]{dp(a, 32), dp(a, 32), dp(a, 32), dp(a, 32),
                    0, 0, 0, 0});
            box.setBackground(bg);
            View handle = new View(a);
            handle.setBackground(SahlUI.rounded(SahlUI.OUTLINE, 999, a));
            LinearLayout.LayoutParams hp = new LinearLayout.LayoutParams(dp(a, 44), dp(a, 5));
            hp.gravity = Gravity.CENTER_HORIZONTAL;
            box.addView(handle, hp);
            TextView t = new TextView(a);
            t.setText(SahlRT.text(title));
            t.setTextSize(17);
            t.setTypeface(SahlUI.font(true));
            t.setTextColor(SahlUI.TEXT);
            box.addView(t, SahlUI.lp(box, 16));
            String current = selected == null ? "" : SahlRT.text(selected);
            for (Object item : (List<?>) options) {
                String[] parts = SahlRT.text(item).split("\\|", -1);
                final String name = parts[0].trim();
                LinearLayout row = new LinearLayout(a);
                row.setOrientation(LinearLayout.HORIZONTAL);
                row.setGravity(Gravity.CENTER_VERTICAL);
                row.setPadding(dp(a, 16), dp(a, 14), dp(a, 16), dp(a, 14));
                boolean active = name.equals(current);
                GradientDrawable rbg = SahlUI.rounded(
                        active ? SahlUI.ACCENT_SOFT : SahlUI.SURFACE_HIGH, 18, a);
                if (active) rbg.setStroke(dp(a, 1), SahlUI.ACCENT);
                row.setBackground(rbg);
                LinearLayout texts = new LinearLayout(a);
                texts.setOrientation(LinearLayout.VERTICAL);
                TextView n = new TextView(a);
                n.setText(name);
                n.setTextSize(15);
                n.setTypeface(SahlUI.font(true));
                n.setTextColor(SahlUI.TEXT);
                texts.addView(n);
                if (parts.length > 1 && !parts[1].trim().isEmpty()) {
                    TextView desc = new TextView(a);
                    desc.setText(parts[1].trim());
                    desc.setTextSize(13);
                    desc.setTypeface(SahlUI.font(false));
                    desc.setTextColor(SahlUI.TEXT_DIM);
                    texts.addView(desc);
                }
                row.addView(texts, new LinearLayout.LayoutParams(
                        0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
                if (parts.length > 2 && !parts[2].trim().isEmpty()) {
                    TextView badge = new TextView(a);
                    badge.setText(parts[2].trim());
                    badge.setTextSize(11);
                    badge.setTypeface(SahlUI.font(true));
                    badge.setTextColor(SahlUI.ACCENT);
                    badge.setPadding(dp(a, 10), dp(a, 4), dp(a, 10), dp(a, 4));
                    badge.setBackground(SahlUI.rounded(SahlUI.ACCENT_SOFT, 999, a));
                    row.addView(badge);
                }
                if (active && SahlIcons.PATHS.containsKey("check_circle")) {
                    SahlUI.IconView check = new SahlUI.IconView(a, "check_circle", SahlUI.ACCENT);
                    int s = dp(a, 24);
                    LinearLayout.LayoutParams cp = new LinearLayout.LayoutParams(s, s);
                    cp.setMarginStart(dp(a, 10));
                    row.addView(check, cp);
                }
                row.setOnClickListener(v -> {
                    d.dismiss();
                    if (onPick != null) {
                        try { SahlRT.callFn(onPick, name); } catch (Throwable ignored) { }
                    }
                });
                box.addView(row, SahlUI.lp(box, 10));
            }
            d.setContentView(box);
            if (d.getWindow() != null) {
                d.getWindow().setBackgroundDrawable(
                        new android.graphics.drawable.ColorDrawable(Color.TRANSPARENT));
                d.getWindow().setLayout(ViewGroup.LayoutParams.MATCH_PARENT,
                        ViewGroup.LayoutParams.WRAP_CONTENT);
                d.getWindow().setGravity(Gravity.BOTTOM);
            }
            d.show();
            box.setTranslationY(dp(a, 80));
            box.animate().translationY(0f).setDuration(300)
                    .setInterpolator(new android.view.animation.DecelerateInterpolator())
                    .start();
        });
        return title;
    }

    // ---------- حركة عناصر ----------
    /** حرك_عنصر(عنصر, "نبض"|"دوران"|"تكبير"|"اهتزاز") */
    public static Object animateView(Object view, Object kind) {
        if (!(view instanceof View)) return view;
        View v = (View) view;
        String k = SahlRT.text(kind);
        v.post(() -> {
            switch (k) {
                case "دوران": case "rotate":
                    v.animate().rotationBy(360f).setDuration(700).start(); break;
                case "نبض": case "pulse":
                    v.animate().scaleX(1.08f).scaleY(1.08f).setDuration(180)
                            .withEndAction(() -> v.animate().scaleX(1f).scaleY(1f)
                                    .setDuration(180).start()).start(); break;
                case "اهتزاز": case "shake":
                    v.animate().translationX(dp(v.getContext(), 8)).setDuration(60)
                            .withEndAction(() -> v.animate().translationX(0f)
                                    .setDuration(120).start()).start(); break;
                default:
                    SahlUI.animate(v, k);
            }
        });
        return view;
    }
}
