package com.sahl.runtime;

import android.animation.ValueAnimator;
import android.app.Activity;
import android.content.Context;
import android.content.res.ColorStateList;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.RippleDrawable;
import android.os.Build;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.animation.DecelerateInterpolator;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import java.util.ArrayList;
import java.util.List;

/**
 * Sahl UI: Material 3 calm design system by default.
 * Tokens follow the Premium App Design skill (Sage light / Night dark):
 * one accent, 90% neutrals, whitespace first, fully-round buttons,
 * real Material Symbols icons, no emoji, precise short motion, RTL first.
 */
public final class SahlUI {
    private SahlUI() {}

    // ---- design tokens (Sage light) ----
    public static final int BG = 0xFFF5F8F4;
    public static final int SURFACE = 0xFFFFFFFF;
    public static final int SURFACE_HIGH = 0xFFE9EFE7;
    public static final int TEXT = 0xFF181D18;
    public static final int TEXT_DIM = 0xFF586056;
    public static final int OUTLINE = 0xFFDDE5DB;
    public static final int ACCENT = 0xFF2F6B45;
    public static final int ON_ACCENT = 0xFFFFFFFF;
    public static final int ACCENT_SOFT = 0xFFD5ECDC;

    private static int dp(Context c, float v) {
        return (int) TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, v,
                c.getResources().getDisplayMetrics());
    }

    private static GradientDrawable rounded(int color, float radiusDp, Context c) {
        GradientDrawable g = new GradientDrawable();
        g.setColor(color);
        g.setCornerRadius(dp(c, radiusDp));
        return g;
    }

    /** Entrance motion: fade + 12dp rise, staggered by child order. */
    private static void enter(View v, int index) {
        v.setAlpha(0f);
        v.setTranslationY(dp(v.getContext(), 12));
        v.animate().alpha(1f).translationY(0f)
                .setDuration(260).setStartDelay(Math.min(index * 40L, 320))
                .setInterpolator(new DecelerateInterpolator()).start();
    }

    public static LinearLayout setup(Activity activity, Object title) {
        SahlRT.activity = activity;
        if (Build.VERSION.SDK_INT >= 17)
            activity.getWindow().getDecorView().setLayoutDirection(View.LAYOUT_DIRECTION_RTL);
        activity.getWindow().setStatusBarColor(BG);
        activity.getWindow().setNavigationBarColor(BG);
        if (Build.VERSION.SDK_INT >= 23)
            activity.getWindow().getDecorView().setSystemUiVisibility(
                    View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR);

        ScrollView scroll = new ScrollView(activity);
        scroll.setBackgroundColor(BG);
        scroll.setFillViewport(true);
        LinearLayout root = new LinearLayout(activity);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(dp(activity, 20), dp(activity, 28), dp(activity, 20), dp(activity, 32));
        scroll.addView(root, new ScrollView.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        activity.setContentView(scroll);
        if (title != null && !SahlRT.text(title).isEmpty()) {
            TextView t = new TextView(activity);
            t.setText(SahlRT.text(title));
            t.setTextSize(24);
            t.setTypeface(Typeface.DEFAULT_BOLD);
            t.setTextColor(TEXT);
            root.addView(t);
            spacer(root, 4);
        }
        return root;
    }

    private static LinearLayout.LayoutParams lp(ViewGroup parent, int topDp) {
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        p.topMargin = dp(parent.getContext(), topDp);
        return p;
    }

    public static TextView title(ViewGroup parent, Object text) {
        TextView t = new TextView(parent.getContext());
        t.setText(SahlRT.text(text));
        t.setTextSize(20);
        t.setTypeface(Typeface.DEFAULT_BOLD);
        t.setTextColor(TEXT);
        t.setLineSpacing(0, 1.4f);
        parent.addView(t, lp(parent, 12));
        enter(t, parent.getChildCount());
        return t;
    }

    public static TextView subtitle(ViewGroup parent, Object text) {
        TextView t = new TextView(parent.getContext());
        t.setText(SahlRT.text(text));
        t.setTextSize(15);
        t.setTextColor(TEXT_DIM);
        t.setLineSpacing(0, 1.55f);
        parent.addView(t, lp(parent, 6));
        enter(t, parent.getChildCount());
        return t;
    }

    public static TextView textView(ViewGroup parent, Object text) {
        TextView t = new TextView(parent.getContext());
        t.setText(SahlRT.text(text));
        t.setTextSize(17);
        t.setTextColor(TEXT);
        t.setLineSpacing(0, 1.55f);
        parent.addView(t, lp(parent, 10));
        enter(t, parent.getChildCount());
        return t;
    }

    public static Object setText(Object view, Object text) {
        if (view instanceof TextView) {
            final TextView t = (TextView) view;
            t.post(() -> {
                t.setText(SahlRT.text(text));
                t.setAlpha(0.35f);
                t.animate().alpha(1f).setDuration(160).start();
            });
        }
        return text;
    }

    public static LinearLayout card(ViewGroup parent) {
        Context c = parent.getContext();
        LinearLayout card = new LinearLayout(c);
        card.setOrientation(LinearLayout.VERTICAL);
        card.setPadding(dp(c, 18), dp(c, 14), dp(c, 18), dp(c, 18));
        GradientDrawable bg = rounded(SURFACE, 26, c);
        bg.setStroke(dp(c, 1), OUTLINE);
        card.setBackground(bg);
        card.setElevation(dp(c, 2));
        parent.addView(card, lp(parent, 16));
        enter(card, parent.getChildCount());
        return card;
    }

    public static LinearLayout row(ViewGroup parent) {
        LinearLayout r = new LinearLayout(parent.getContext());
        r.setOrientation(LinearLayout.HORIZONTAL);
        r.setGravity(Gravity.CENTER_VERTICAL);
        parent.addView(r, lp(parent, 10));
        return r;
    }

    public static LinearLayout column(ViewGroup parent) {
        LinearLayout col = new LinearLayout(parent.getContext());
        col.setOrientation(LinearLayout.VERTICAL);
        parent.addView(col, lp(parent, 10));
        return col;
    }

    public static View spacer(ViewGroup parent, Object heightDp) {
        View v = new View(parent.getContext());
        int h = heightDp instanceof Number ? (int) SahlRT.num(heightDp) : 16;
        parent.addView(v, new LinearLayout.LayoutParams(1, dp(parent.getContext(), h)));
        return v;
    }

    public interface Click { void run(); }

    public static Button button(ViewGroup parent, Object label, Object icon, final Click click) {
        Context c = parent.getContext();
        Button b = new Button(c);
        b.setText(SahlRT.text(label));
        b.setTextSize(15);
        b.setTypeface(Typeface.DEFAULT_BOLD);
        b.setTextColor(ON_ACCENT);
        b.setAllCaps(false);
        b.setMinHeight(dp(c, 52));
        b.setPadding(dp(c, 20), dp(c, 12), dp(c, 20), dp(c, 12));
        GradientDrawable bg = rounded(ACCENT, 999, c);
        b.setBackground(new RippleDrawable(
                ColorStateList.valueOf(0x33FFFFFF), bg, null));
        b.setElevation(dp(c, 2));
        if (icon != null && SahlIcons.PATHS.containsKey(SahlRT.text(icon))) {
            IconDrawable d = new IconDrawable(SahlRT.text(icon), ON_ACCENT);
            int s = dp(c, 20);
            d.setBounds(0, 0, s, s);
            b.setCompoundDrawablesRelative(d, null, null, null);
            b.setCompoundDrawablePadding(dp(c, 10));
        }
        b.setOnClickListener(v -> {
            v.animate().scaleX(0.97f).scaleY(0.97f).setDuration(90)
                    .withEndAction(() -> v.animate().scaleX(1f).scaleY(1f).setDuration(140).start())
                    .start();
            if (click != null) {
                try { click.run(); }
                catch (Throwable e) { SahlRT.print("خطأ: " + e.getMessage()); }
            }
        });
        boolean inRow = parent instanceof LinearLayout
                && ((LinearLayout) parent).getOrientation() == LinearLayout.HORIZONTAL;
        LinearLayout.LayoutParams p = inRow
                ? new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
                : lp(parent, 12);
        if (inRow) { p.setMarginStart(dp(c, 4)); p.setMarginEnd(dp(c, 4)); }
        parent.addView(b, p);
        enter(b, parent.getChildCount());
        return b;
    }

    public static EditText input(ViewGroup parent, Object hint) {
        Context c = parent.getContext();
        EditText e = new EditText(c);
        e.setHint(SahlRT.text(hint));
        e.setTextSize(16);
        e.setTextColor(TEXT);
        e.setHintTextColor(TEXT_DIM);
        e.setPadding(dp(c, 18), dp(c, 14), dp(c, 18), dp(c, 14));
        GradientDrawable bg = rounded(SURFACE_HIGH, 28, c);
        e.setBackground(bg);
        parent.addView(e, lp(parent, 12));
        enter(e, parent.getChildCount());
        return e;
    }

    public static Object inputValue(Object view) {
        return view instanceof EditText ? ((EditText) view).getText().toString() : "";
    }

    public static View icon(ViewGroup parent, Object name, Object sizeDp) {
        Context c = parent.getContext();
        IconView v = new IconView(c, SahlRT.text(name), ACCENT);
        int s = dp(c, sizeDp instanceof Number ? (float) SahlRT.num(sizeDp) : 28);
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(s, s);
        p.topMargin = dp(c, 10);
        parent.addView(v, p);
        enter(v, parent.getChildCount());
        return v;
    }

    /** شريط_تقدم(نسبة): calm Material progress bar, value 0..100. */
    public static android.widget.ProgressBar progress(ViewGroup parent, Object percent) {
        Context c = parent.getContext();
        android.widget.ProgressBar bar = new android.widget.ProgressBar(
                c, null, android.R.attr.progressBarStyleHorizontal);
        bar.setMax(100);
        bar.setProgress(clampPercent(percent));
        bar.getProgressDrawable().setColorFilter(ACCENT,
                android.graphics.PorterDuff.Mode.SRC_IN);
        LinearLayout.LayoutParams p = lp(parent, 12);
        p.height = dp(c, 10);
        parent.addView(bar, p);
        enter(bar, parent.getChildCount());
        return bar;
    }

    public static Object setProgress(Object view, Object percent) {
        if (view instanceof android.widget.ProgressBar) {
            final android.widget.ProgressBar bar = (android.widget.ProgressBar) view;
            final int target = clampPercent(percent);
            bar.post(() -> android.animation.ObjectAnimator
                    .ofInt(bar, "progress", bar.getProgress(), target)
                    .setDuration(350).start());
        }
        return percent;
    }

    private static int clampPercent(Object percent) {
        int v = percent instanceof Number ? (int) SahlRT.num(percent) : 0;
        return Math.max(0, Math.min(100, v));
    }

    /** مفتاح("نص"): Material switch row. قيمة_المفتاح(م) reads it. */
    public static android.widget.Switch toggle(ViewGroup parent, Object label) {
        Context c = parent.getContext();
        android.widget.Switch sw = new android.widget.Switch(c);
        sw.setText(SahlRT.text(label));
        sw.setTextSize(16);
        sw.setTextColor(TEXT);
        sw.setPadding(dp(c, 8), dp(c, 12), dp(c, 8), dp(c, 12));
        parent.addView(sw, lp(parent, 10));
        enter(sw, parent.getChildCount());
        return sw;
    }

    public static Object toggleValue(Object view) {
        return view instanceof android.widget.Switch
                && ((android.widget.Switch) view).isChecked();
    }

    /** Built-in Lottie-style animated component (subset player, calm loop). */
    public static View lottie(ViewGroup parent, Object name) {
        Context c = parent.getContext();
        LottieView v = new LottieView(c, SahlRT.text(name));
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(dp(c, 120), dp(c, 120));
        p.gravity = Gravity.CENTER_HORIZONTAL;
        p.topMargin = dp(c, 14);
        parent.addView(v, p);
        enter(v, parent.getChildCount());
        return v;
    }

    // ---------- Material icon rendering (SVG path subset parser) ----------
    public static Path parseSvgPath(String d) {
        Path path = new Path();
        List<String> toks = new ArrayList<>();
        int i = 0;
        while (i < d.length()) {
            char ch = d.charAt(i);
            if (Character.isLetter(ch)) { toks.add(String.valueOf(ch)); i++; }
            else if (ch == '-' || ch == '.' || Character.isDigit(ch)) {
                int j = i + 1;
                boolean dot = ch == '.';
                while (j < d.length()) {
                    char cj = d.charAt(j);
                    if (Character.isDigit(cj)) j++;
                    else if (cj == '.' && !dot) { dot = true; j++; }
                    else if (cj == '-' && (d.charAt(j - 1) == 'e' || d.charAt(j - 1) == 'E')) j++;
                    else break;
                }
                toks.add(d.substring(i, j)); i = j;
            } else i++;
        }
        float cx = 0, cy = 0, sx = 0, sy = 0, px = 0, py = 0;
        String cmd = "";
        int k = 0;
        java.util.function.Supplier<Float> next = () -> Float.parseFloat(toks.get(0));
        // manual cursor via array
        int[] cur = {0};
        java.util.function.Supplier<Float> num = () -> Float.parseFloat(toks.get(cur[0]++));
        while (cur[0] < toks.size()) {
            String t = toks.get(cur[0]);
            if (t.length() == 1 && Character.isLetter(t.charAt(0))) { cmd = t; cur[0]++; }
            boolean rel = Character.isLowerCase(cmd.charAt(0));
            switch (Character.toUpperCase(cmd.charAt(0))) {
                case 'M': {
                    float x = num.get(), y = num.get();
                    if (rel) { x += cx; y += cy; }
                    path.moveTo(x, y); cx = sx = x; cy = sy = y;
                    cmd = rel ? "l" : "L";
                    break;
                }
                case 'L': {
                    float x = num.get(), y = num.get();
                    if (rel) { x += cx; y += cy; }
                    path.lineTo(x, y); cx = x; cy = y;
                    break;
                }
                case 'H': {
                    float x = num.get(); if (rel) x += cx;
                    path.lineTo(x, cy); cx = x;
                    break;
                }
                case 'V': {
                    float y = num.get(); if (rel) y += cy;
                    path.lineTo(cx, y); cy = y;
                    break;
                }
                case 'C': {
                    float x1 = num.get(), y1 = num.get(), x2 = num.get(), y2 = num.get(),
                            x = num.get(), y = num.get();
                    if (rel) { x1 += cx; y1 += cy; x2 += cx; y2 += cy; x += cx; y += cy; }
                    path.cubicTo(x1, y1, x2, y2, x, y);
                    px = x2; py = y2; cx = x; cy = y;
                    break;
                }
                case 'S': {
                    float x2 = num.get(), y2 = num.get(), x = num.get(), y = num.get();
                    if (rel) { x2 += cx; y2 += cy; x += cx; y += cy; }
                    path.cubicTo(2 * cx - px, 2 * cy - py, x2, y2, x, y);
                    px = x2; py = y2; cx = x; cy = y;
                    break;
                }
                case 'Q': {
                    float x1 = num.get(), y1 = num.get(), x = num.get(), y = num.get();
                    if (rel) { x1 += cx; y1 += cy; x += cx; y += cy; }
                    path.quadTo(x1, y1, x, y);
                    px = x1; py = y1; cx = x; cy = y;
                    break;
                }
                case 'T': {
                    float x = num.get(), y = num.get();
                    if (rel) { x += cx; y += cy; }
                    float qx = 2 * cx - px, qy = 2 * cy - py;
                    path.quadTo(qx, qy, x, y);
                    px = qx; py = qy; cx = x; cy = y;
                    break;
                }
                case 'A': {
                    num.get(); num.get(); num.get(); num.get(); num.get();
                    float x = num.get(), y = num.get();
                    if (rel) { x += cx; y += cy; }
                    path.lineTo(x, y); cx = x; cy = y;
                    break;
                }
                case 'Z':
                    path.close(); cx = sx; cy = sy;
                    break;
                default:
                    cur[0]++;
            }
        }
        return path;
    }

    public static class IconDrawable extends android.graphics.drawable.Drawable {
        private final Path path;
        private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
        public IconDrawable(String name, int color) {
            String d = SahlIcons.PATHS.get(name);
            path = d == null ? new Path() : parseSvgPath(d);
            paint.setColor(color);
            paint.setStyle(Paint.Style.FILL);
        }
        @Override public void draw(Canvas canvas) {
            android.graphics.Rect b = getBounds();
            canvas.save();
            canvas.translate(b.left, b.top);
            float s = Math.min(b.width(), b.height()) / 960f;
            canvas.scale(s, s);
            canvas.translate(0, 960);
            canvas.drawPath(path, paint);
            canvas.restore();
        }
        @Override public void setAlpha(int a) { paint.setAlpha(a); }
        @Override public void setColorFilter(android.graphics.ColorFilter f) { paint.setColorFilter(f); }
        @Override public int getOpacity() { return android.graphics.PixelFormat.TRANSLUCENT; }
    }

    public static class IconView extends View {
        private final IconDrawable drawable;
        public IconView(Context c, String name, int color) {
            super(c);
            drawable = new IconDrawable(name, color);
        }
        @Override protected void onDraw(Canvas canvas) {
            drawable.setBounds(0, 0, getWidth(), getHeight());
            drawable.draw(canvas);
        }
    }

    /** Calm looping animation: soft circle + drawing check (Lottie-style). */
    public static class LottieView extends View {
        private float progress = 0f;
        private final Paint fill = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint stroke = new Paint(Paint.ANTI_ALIAS_FLAG);
        public LottieView(Context c, String name) {
            super(c);
            fill.setColor(ACCENT_SOFT);
            stroke.setColor(ACCENT);
            stroke.setStyle(Paint.Style.STROKE);
            stroke.setStrokeCap(Paint.Cap.ROUND);
            stroke.setStrokeJoin(Paint.Join.ROUND);
            ValueAnimator anim = ValueAnimator.ofFloat(0f, 1f);
            anim.setDuration(2400);
            anim.setRepeatCount(ValueAnimator.INFINITE);
            anim.setRepeatMode(ValueAnimator.RESTART);
            anim.addUpdateListener(a -> { progress = (float) a.getAnimatedValue(); invalidate(); });
            anim.start();
        }
        @Override protected void onDraw(Canvas canvas) {
            float w = getWidth(), h = getHeight();
            float cx = w / 2, cy = h / 2;
            float r = Math.min(w, h) * 0.36f;
            float pulse = 1f + 0.05f * (float) Math.sin(progress * Math.PI * 2);
            canvas.drawCircle(cx, cy, r * pulse, fill);
            stroke.setStrokeWidth(r * 0.16f);
            float t = Math.min(1f, progress / 0.45f);
            Path check = new Path();
            float x1 = cx - r * 0.45f, y1 = cy + r * 0.02f;
            float x2 = cx - r * 0.12f, y2 = cy + r * 0.36f;
            float x3 = cx + r * 0.5f, y3 = cy - r * 0.38f;
            check.moveTo(x1, y1);
            if (t < 0.4f) {
                float f = t / 0.4f;
                check.lineTo(x1 + (x2 - x1) * f, y1 + (y2 - y1) * f);
            } else {
                float f = (t - 0.4f) / 0.6f;
                check.lineTo(x2, y2);
                check.lineTo(x2 + (x3 - x2) * f, y2 + (y3 - y2) * f);
            }
            canvas.drawPath(check, stroke);
        }
    }
}
