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
        String p = SahlRT.text(path);
        Typeface tf = loadTypeface(p);
        if (tf == null) return "";
        SahlUI.FONT = tf;
        currentFontPackName = null;
        Typeface bold = null;
        for (String suffix : new String[]{"-bold", "-semibold", "_bold"}) {
            bold = loadTypeface(p.replace(".ttf", suffix + ".ttf")
                    .replace(".otf", suffix + ".otf"));
            if (bold != null) break;
        }
        SahlUI.FONT_BOLD = bold;  // فاضي = عريض مصنوع من العادي
        return p;
    }

    /** نوع_خط("عنوان"|"عريض"|"عادي"|"افتراضي"): نمط الحزمة الحالية أو الافتراضي. */
    public static Object fontStyle(Object style) {
        String s = SahlRT.text(style);
        if (s.equals("افتراضي") || s.equals("default")) {
            SahlUI.FONT = null;
            SahlUI.FONT_BOLD = null;
            currentFontPackName = null;
            return s;
        }
        String canon = canonFontStyle(s);
        java.util.Map<String, FontStyleEntry> styles =
                currentFontPackName == null ? null
                        : FONT_PACKS.get(currentFontPackName);
        if (canon != null && styles != null) {
            FontStyleEntry entry = styles.get(canon);
            if (entry != null && entry.typeface != null)
                SahlUI.FONT = entry.bold
                        ? Typeface.create(entry.typeface, Typeface.BOLD)
                        : entry.typeface;
        }
        return s;
    }

    // ---------- موجة 13: زجاج سائل / تدرجات / حزم خطوط ----------
    // واجهات سهل الموثقة للوكلاء (AGENTS):
    //   زجاج_سائل { } / زجاج_سائل({"شفافية":0.55،"ضبابية":18،"حواف":28}) { }
    //   زجاج_سائل(عنصر، مواصفة؟) تطبيق على عنصر — شفافية وحدود ولمعة
    //     من غير ضبابية خلفية (الضبابية في صورة الكتلة بس).
    //   زر_زجاجي("نص"، "icon"؟، دالة؟) / بطاقة_زجاجية(مواصفة؟)
    //   خلفية_متدرجة() / (["#..","#.."]، "قطري"؟) / (عنصر، ألوان، اتجاه؟)
    //   بطاقة_متدرجة(مواصفة؟) / زر_متدرج("نص"، "icon"؟، دالة؟)
    //   متدرجة({"ألوان":[...],"اتجاه":"قطري"}) { } / زجاجية(مواصفة؟) { }
    //   حزمة_خط("اسم"، {"عادي":"fonts/plex.ttf","عنوان":"fonts/kufi.ttf"})
    //   حزمة_خط("اسم") إعادة تطبيق / طبق_خط(عنصر، "عنوان")
    //   حزم_خطوط() / حزمة_الخط_الحالية() / يدعم_ضبابية_زجاج()
    // حدود صادقة: ضبابية الخلفية الحقيقية بلقطة من ورا العنصر +
    // RenderEffect على API 31+ بس؛ تحت كده زجاج شفاف بحدود ولمعة
    // وظل من غير أي ادعاء blur. ملف خط ناقص = بديل آمن وبيتبلغ
    // في قائمة «مفقود» من حزمة_خط.

    /** يدعم_ضبابية_زجاج(): RenderEffect متاح من Android 12 (API 31). */
    public static Object supportsGlassBlur() {
        return android.os.Build.VERSION.SDK_INT >= 31;
    }

    private static Map<?, ?> specMap(Object spec) {
        return spec instanceof Map ? (Map<?, ?>) spec : null;
    }
    private static Object specGet(Map<?, ?> m, String... keys) {
        if (m == null) return null;
        for (String k : keys) if (m.containsKey(k)) return m.get(k);
        return null;
    }
    private static float specNum(Map<?, ?> m, float fallback, float lo,
                                 float hi, String... keys) {
        Object v = specGet(m, keys);
        return v instanceof Number
                ? Math.max(lo, Math.min(hi, num(v, fallback))) : fallback;
    }
    private static boolean specBool(Map<?, ?> m, boolean fallback,
                                    String... keys) {
        Object v = specGet(m, keys);
        return v == null ? fallback : SahlRT.truthy(v);
    }
    private static int withAlpha(int c, float alpha) {
        return Color.argb(Math.round(255f * Math.max(0f,
                Math.min(1f, alpha))), Color.red(c), Color.green(c),
                Color.blue(c));
    }
    private static int lighten(int c, float f) {
        return Color.rgb(
                Math.round(Color.red(c) + (255 - Color.red(c)) * f),
                Math.round(Color.green(c) + (255 - Color.green(c)) * f),
                Math.round(Color.blue(c) + (255 - Color.blue(c)) * f));
    }

    /** رسم الزجاج السائل: تعبئة شفافة متدرجة + حدود متدرجة + لمعة. */
    public static final class LiquidGlassDrawable
            extends android.graphics.drawable.Drawable {
        private final int tint;
        private final float opacity, radiusPx, borderPx, highlight;
        private final float borderAlpha;
        private float sheenPhase = 0f;
        private int alpha = 255;
        private final android.graphics.Paint paint =
                new android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG);

        LiquidGlassDrawable(int tint, float opacity, float radiusPx,
                            float borderPx, float highlight,
                            float borderAlpha) {
            this.tint = tint;
            this.opacity = opacity;
            this.radiusPx = radiusPx;
            this.borderPx = borderPx;
            this.highlight = highlight;
            this.borderAlpha = borderAlpha;
        }
        void setSheenPhase(float phase) {
            sheenPhase = phase;
            invalidateSelf();
        }
        @Override public void draw(android.graphics.Canvas canvas) {
            android.graphics.Rect b = getBounds();
            if (b.width() <= 0 || b.height() <= 0) return;
            float inset = borderPx / 2f;
            android.graphics.RectF r = new android.graphics.RectF(
                    b.left + inset, b.top + inset,
                    b.right - inset, b.bottom - inset);
            android.graphics.Path path = new android.graphics.Path();
            path.addRoundRect(r, radiusPx, radiusPx,
                    android.graphics.Path.Direction.CW);
            float a = alpha / 255f;
            // تعبئة: أفتح من فوق وأشف من تحت (إحساس سائل)
            paint.setStyle(android.graphics.Paint.Style.FILL);
            paint.setShader(new android.graphics.LinearGradient(
                    r.left, r.top, r.left, r.bottom,
                    withAlpha(lighten(tint, 0.35f), opacity * a),
                    withAlpha(tint, opacity * 0.72f * a),
                    android.graphics.Shader.TileMode.CLAMP));
            canvas.drawPath(path, paint);
            // لمعة قطرية متحركة مقصوصة على شكل البطاقة
            if (highlight > 0f) {
                canvas.save();
                canvas.clipPath(path);
                float w = r.width(), h = r.height();
                float cx = r.left - w * 0.4f + sheenPhase * w * 1.8f;
                paint.setShader(new android.graphics.LinearGradient(
                        cx - w * 0.28f, r.top, cx + w * 0.28f, r.bottom,
                        new int[]{Color.TRANSPARENT,
                                withAlpha(Color.WHITE,
                                        highlight * 0.35f * a),
                                Color.TRANSPARENT},
                        new float[]{0f, 0.5f, 1f},
                        android.graphics.Shader.TileMode.CLAMP));
                canvas.drawRect(r, paint);
                // خط إضاءة علوي ناعم
                paint.setShader(new android.graphics.LinearGradient(
                        r.left, r.top, r.right, r.top,
                        new int[]{Color.TRANSPARENT,
                                withAlpha(Color.WHITE,
                                        highlight * 0.8f * a),
                                Color.TRANSPARENT},
                        new float[]{0f, 0.5f, 1f},
                        android.graphics.Shader.TileMode.CLAMP));
                paint.setStyle(android.graphics.Paint.Style.STROKE);
                paint.setStrokeWidth(Math.max(1f, borderPx));
                float y = r.top + borderPx;
                canvas.drawLine(r.left + radiusPx * 0.6f, y,
                        r.right - radiusPx * 0.6f, y, paint);
                canvas.restore();
            }
            // حدود متدرجة: بيضاء مضيئة من فوق لخافتة من تحت
            paint.setStyle(android.graphics.Paint.Style.STROKE);
            paint.setStrokeWidth(borderPx);
            paint.setShader(new android.graphics.LinearGradient(
                    r.left, r.top, r.right, r.bottom,
                    withAlpha(Color.WHITE, borderAlpha * a),
                    withAlpha(tint, borderAlpha * 0.35f * a),
                    android.graphics.Shader.TileMode.CLAMP));
            canvas.drawPath(path, paint);
            paint.setShader(null);
        }
        @Override public void setAlpha(int alpha) {
            this.alpha = alpha;
            invalidateSelf();
        }
        @Override public void setColorFilter(
                android.graphics.ColorFilter colorFilter) {
            paint.setColorFilter(colorFilter);
            invalidateSelf();
        }
        @Override public int getOpacity() {
            return android.graphics.PixelFormat.TRANSLUCENT;
        }
    }

    private static LiquidGlassDrawable liquidDrawable(Context c,
                                                      Map<?, ?> spec) {
        int tint = color(specGet(spec, "لون", "tint", "tint_color"),
                SahlUI.SURFACE);
        float opacity = specNum(spec, SahlUI.GLASS_OPACITY, 0.05f, 0.95f,
                "شفافية", "opacity", "alpha");
        float radius = specNum(spec, SahlUI.GLASS_RADIUS, 0, 96,
                "حواف", "radius");
        float border = specNum(spec, Math.max(1f, SahlUI.BORDER_WIDTH),
                0, 8, "سمك_حدود", "border_width");
        float highlight = specNum(spec, SahlUI.GLASS_HIGHLIGHT, 0, 1,
                "لمعة", "highlight");
        return new LiquidGlassDrawable(tint, opacity, dp(c, radius),
                dp(c, border), highlight, SahlUI.GLASS_BORDER_ALPHA);
    }

    private static void roundedOutline(View v, float radiusDp) {
        final float r = dp(v.getContext(), radiusDp);
        v.setOutlineProvider(new android.view.ViewOutlineProvider() {
            @Override public void getOutline(View view,
                                             android.graphics.Outline o) {
                o.setRoundRect(0, 0, view.getWidth(), view.getHeight(), r);
            }
        });
        v.setClipToOutline(true);
    }

    private static void animateSheen(final View host,
                                     final LiquidGlassDrawable drawable,
                                     Map<?, ?> spec) {
        if (!specBool(spec, true, "حركة", "animated")
                || SahlUI.reducedMotion(host.getContext())) return;
        final android.animation.ValueAnimator anim =
                android.animation.ValueAnimator.ofFloat(0f, 1f);
        anim.setDuration(3600);
        anim.setRepeatCount(android.animation.ValueAnimator.INFINITE);
        anim.setRepeatMode(android.animation.ValueAnimator.REVERSE);
        anim.setInterpolator(
                new android.view.animation.AccelerateDecelerateInterpolator());
        anim.addUpdateListener(a -> drawable.setSheenPhase(
                (Float) a.getAnimatedValue()));
        host.addOnAttachStateChangeListener(
                new View.OnAttachStateChangeListener() {
                    @Override public void onViewAttachedToWindow(View v) {
                        if (!anim.isStarted()) anim.start();
                    }
                    @Override public void onViewDetachedFromWindow(View v) {
                        anim.cancel();
                    }
                });
        if (host.isAttachedToWindow()) anim.start();
    }

    /** ضغط ناعم: تصغير خفيف من غير ما يسرق اللمس من الأولاد/الزر. */
    private static void attachPress(final View v, Map<?, ?> spec) {
        if (!specBool(spec, true, "ضغط", "press")) return;
        v.setOnTouchListener((view, event) -> {
            int action = event.getActionMasked();
            if (action == android.view.MotionEvent.ACTION_DOWN) {
                view.animate().scaleX(0.98f).scaleY(0.98f)
                        .setDuration(90).start();
            } else if (action == android.view.MotionEvent.ACTION_UP
                    || action == android.view.MotionEvent.ACTION_CANCEL) {
                view.animate().scaleX(1f).scaleY(1f)
                        .setDuration(160).start();
            }
            return false;
        });
    }

    /**
     * زجاج_سائل { } (كتلة) / بطاقة_زجاجية(مواصفة): حاوية زجاج سائل.
     * على API 31+ و«ضبابية» أكبر من صفر: لقطة حقيقية من اللي ورا
     * العنصر بتتضبب بـRenderEffect وبتتحدث مع التمرير/التخطيط؛
     * غير كده شفافية وحدود ولمعة وظل بس (من غير ادعاء blur).
     */
    public static LinearLayout liquidGlass(ViewGroup parent, Object specObj) {
        Context c = parent.getContext();
        Map<?, ?> spec = specMap(specObj);
        float radius = specNum(spec, SahlUI.GLASS_RADIUS, 0, 96,
                "حواف", "radius");
        float shadow = specNum(spec, SahlUI.SHADOW_SOFT, 0, 32,
                "ظل", "shadow", "elevation");
        float blur = specNum(spec, SahlUI.GLASS_BLUR, 0, 64,
                "ضبابية", "blur", "blur_radius");
        int pad = dp(c, specNum(spec, 20, 0, 64, "حشوة", "padding"));

        final FrameLayout wrapper = new FrameLayout(c);
        roundedOutline(wrapper, radius);
        SahlUI.softShadow(wrapper, shadow);

        final ImageView backdrop = new ImageView(c);
        backdrop.setScaleType(ImageView.ScaleType.FIT_XY);
        backdrop.setImportantForAccessibility(
                View.IMPORTANT_FOR_ACCESSIBILITY_NO);
        boolean wantBlur = blur > 0f
                && android.os.Build.VERSION.SDK_INT >= 31;
        if (wantBlur) {
            wrapper.addView(backdrop, new FrameLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT,
                    ViewGroup.LayoutParams.MATCH_PARENT));
        }

        LinearLayout content = new LinearLayout(c);
        content.setOrientation(LinearLayout.VERTICAL);
        content.setPadding(pad, dp(c, 16), pad, dp(c, 20));
        LiquidGlassDrawable drawable = liquidDrawable(c, spec);
        content.setBackground(drawable);
        wrapper.addView(content, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT));
        parent.addView(wrapper, SahlUI.lp(parent, 16));
        animateSheen(wrapper, drawable, spec);
        attachPress(wrapper, spec);
        if (wantBlur) installBackdropBlur(wrapper, backdrop, blur);
        SahlUI.enter(wrapper, parent.getChildCount());
        return content;
    }

    /** لقطة خلفية مضببة (API 31+ بس — النداء محروس قبلها). */
    private static void installBackdropBlur(final FrameLayout wrapper,
                                            final ImageView backdrop,
                                            final float blurDp) {
        final boolean[] capturing = {false};
        final long[] last = {0L};
        final Runnable capture = () -> {
            if (capturing[0] || wrapper.getWidth() <= 0
                    || wrapper.getHeight() <= 0
                    || !wrapper.isAttachedToWindow()) return;
            long now = android.os.SystemClock.uptimeMillis();
            if (now - last[0] < 120) return;
            last[0] = now;
            capturing[0] = true;
            int oldVisibility = wrapper.getVisibility();
            try {
                View root = wrapper.getRootView();
                int w = wrapper.getWidth(), h = wrapper.getHeight();
                float scale = Math.min(0.5f,
                        720f / Math.max(w, h));
                Bitmap bmp = Bitmap.createBitmap(
                        Math.max(1, Math.round(w * scale)),
                        Math.max(1, Math.round(h * scale)),
                        Bitmap.Config.ARGB_8888);
                android.graphics.Canvas canvas =
                        new android.graphics.Canvas(bmp);
                int[] wrapLoc = new int[2];
                int[] rootLoc = new int[2];
                wrapper.getLocationOnScreen(wrapLoc);
                root.getLocationOnScreen(rootLoc);
                canvas.scale(scale, scale);
                canvas.translate(-(wrapLoc[0] - rootLoc[0]),
                        -(wrapLoc[1] - rootLoc[1]));
                wrapper.setVisibility(View.INVISIBLE);
                root.draw(canvas);
                wrapper.setVisibility(oldVisibility);
                backdrop.setImageBitmap(bmp);
                if (android.os.Build.VERSION.SDK_INT >= 31) {
                    float r = dp(wrapper.getContext(), blurDp);
                    backdrop.setRenderEffect(
                            android.graphics.RenderEffect.createBlurEffect(
                                    r, r,
                                    android.graphics.Shader.TileMode.CLAMP));
                }
            } catch (Throwable ignored) {
                // فشل اللقطة = زجاج شفاف بس، من غير ادعاء ضبابية
                wrapper.setVisibility(oldVisibility);
            } finally {
                capturing[0] = false;
            }
        };
        wrapper.post(capture);
        wrapper.addOnLayoutChangeListener(
                (v, l, t, r, b, ol, ot, orr, ob) -> v.post(capture));
        final android.view.ViewTreeObserver.OnScrollChangedListener scroll =
                () -> wrapper.post(capture);
        wrapper.getViewTreeObserver().addOnScrollChangedListener(scroll);
        wrapper.addOnAttachStateChangeListener(
                new View.OnAttachStateChangeListener() {
                    @Override public void onViewAttachedToWindow(View v) {
                        v.post(capture);
                    }
                    @Override public void onViewDetachedFromWindow(View v) {
                        if (v.getViewTreeObserver().isAlive())
                            v.getViewTreeObserver()
                                    .removeOnScrollChangedListener(scroll);
                    }
                });
    }

    /**
     * زجاج_سائل(عنصر، مواصفة؟): تطبيق الزجاج على عنصر موجود —
     * شفافية وحدود متدرجة ولمعة وظل وضغط، من غير ضبابية خلفية
     * (العنصر الموجود مالوش طبقة خلفية منفصلة؛ الكتلة هي اللي
     * بتعمل الضبابية الحقيقية على API 31+).
     */
    public static Object applyLiquidGlass(Object view) {
        return applyLiquidGlass(view, null);
    }
    public static Object applyLiquidGlass(Object view, Object specObj) {
        if (!(view instanceof View)) return view;
        View v = (View) view;
        Map<?, ?> spec = specMap(specObj);
        float radius = specNum(spec, SahlUI.GLASS_RADIUS, 0, 96,
                "حواف", "radius");
        LiquidGlassDrawable drawable = liquidDrawable(v.getContext(), spec);
        v.setBackground(drawable);
        roundedOutline(v, radius);
        SahlUI.softShadow(v, specNum(spec, SahlUI.SHADOW_SOFT, 0, 32,
                "ظل", "shadow", "elevation"));
        animateSheen(v, drawable, spec);
        attachPress(v, spec);
        return view;
    }

    // ---------- تدرجات ----------
    private static int[] gradientColors(Object colorsObj) {
        if (colorsObj instanceof List) {
            List<?> list = (List<?>) colorsObj;
            if (list.size() >= 2) {
                int[] out = new int[Math.min(6, list.size())];
                for (int i = 0; i < out.length; i++)
                    out[i] = color(list.get(i), SahlUI.GRAD_A);
                return out;
            }
        }
        return new int[]{SahlUI.GRAD_A, SahlUI.GRAD_B, SahlUI.GRAD_C};
    }
    private static GradientDrawable.Orientation orientationFor(
            Map<?, ?> spec) {
        Object dir = specGet(spec, "اتجاه", "direction", "orientation");
        String d = dir == null ? "" : SahlRT.text(dir);
        switch (d) {
            case "أفقي": case "horizontal": case "left_right":
            case "يمين": case "right":
                return GradientDrawable.Orientation.LEFT_RIGHT;
            case "يسار": case "left":
                return GradientDrawable.Orientation.RIGHT_LEFT;
            case "عمودي": case "vertical": case "top_bottom":
            case "تحت": case "down":
                return GradientDrawable.Orientation.TOP_BOTTOM;
            case "فوق": case "up":
                return GradientDrawable.Orientation.BOTTOM_TOP;
            case "قطري_عكسي": case "diagonal_reverse": case "tr_bl":
                return GradientDrawable.Orientation.TR_BL;
            case "قطري": case "diagonal": case "tl_br":
                return GradientDrawable.Orientation.TL_BR;
            default:
                break;
        }
        float angle = specNum(spec, SahlUI.GRADIENT_ANGLE, 0, 360,
                "زاوية", "angle");
        int sector = Math.round(((angle % 360f) + 360f) % 360f / 45f) % 8;
        GradientDrawable.Orientation[] all = {
                GradientDrawable.Orientation.LEFT_RIGHT,
                GradientDrawable.Orientation.BL_TR,
                GradientDrawable.Orientation.BOTTOM_TOP,
                GradientDrawable.Orientation.BR_TL,
                GradientDrawable.Orientation.RIGHT_LEFT,
                GradientDrawable.Orientation.TR_BL,
                GradientDrawable.Orientation.TOP_BOTTOM,
                GradientDrawable.Orientation.TL_BR};
        return all[sector];
    }
    /** خلفية متدرجة جاهزة من ألوان/مواصفة وحواف (قابلة لإعادة الاستخدام). */
    public static GradientDrawable gradientDrawable(Context c,
                                                    Object specObj,
                                                    float radiusDp) {
        Map<?, ?> spec = specMap(specObj);
        Object colors = spec != null
                ? specGet(spec, "ألوان", "colors") : specObj;
        GradientDrawable bg = new GradientDrawable(
                orientationFor(spec), gradientColors(colors));
        bg.setCornerRadius(dp(c, radiusDp));
        Object stroke = specGet(spec, "حدود", "stroke", "stroke_color");
        if (stroke != null)
            bg.setStroke(dp(c, specNum(spec, 1, 0, 8,
                    "سمك_حدود", "border_width")),
                    color(stroke, SahlUI.OUTLINE));
        return bg;
    }

    /**
     * خلفية_متدرجة(): تدرج التوكنات على خلفية الشاشة الحالية.
     * خلفية_متدرجة(["#..","#.."]، "قطري"؟) / (مواصفة) على الشاشة.
     * خلفية_متدرجة(عنصر، ألوان/مواصفة، اتجاه؟) على عنصر بعينه.
     */
    public static Object gradientBackground() {
        return gradientBackground(null, null, null);
    }
    public static Object gradientBackground(Object a) {
        if (a instanceof View) return gradientBackground(a, null, null);
        return gradientBackground(null, a, null);
    }
    public static Object gradientBackground(Object a, Object b) {
        if (a instanceof View) return gradientBackground(a, b, null);
        return gradientBackground(null, a, b);
    }
    public static Object gradientBackground(Object target, Object colors,
                                            Object direction) {
        View view = target instanceof View ? (View) target : null;
        if (view == null) {
            ViewGroup root = SahlUI.currentRoot();
            if (root == null) return null;
            view = root.getParent() instanceof View
                    ? (View) root.getParent() : root;
            if (view.getParent() instanceof View
                    && ((View) view.getParent()).getParent() == null)
                view = (View) view.getParent();
        }
        Object specObj = colors;
        if (direction != null && !(colors instanceof Map)) {
            Map<Object, Object> m = new java.util.LinkedHashMap<>();
            if (colors instanceof List) m.put("ألوان", colors);
            m.put("اتجاه", direction);
            specObj = m;
        }
        float radius = specNum(specMap(specObj),
                target instanceof View ? SahlUI.RADIUS : 0, 0, 999,
                "حواف", "radius");
        view.setBackground(gradientDrawable(view.getContext(), specObj,
                radius));
        return target != null ? target : true;
    }

    /** زر_متدرج("نص"، "icon"؟، دالة؟): زر هادي بتدرج التوكنات. */
    public static android.widget.Button gradientButton(ViewGroup parent,
                                                       Object label) {
        return gradientButton(parent, label, null, null);
    }
    public static android.widget.Button gradientButton(ViewGroup parent,
                                                       Object label,
                                                       Object iconOrFn) {
        return gradientButton(parent, label, iconOrFn, null);
    }
    public static android.widget.Button gradientButton(
            ViewGroup parent, Object label, Object iconOrFn,
            final Object fn) {
        Context c = parent.getContext();
        android.widget.Button b = new android.widget.Button(c);
        b.setText(SahlRT.text(label));
        b.setTextSize(14);
        b.setTypeface(SahlUI.font(true));
        b.setTextColor(SahlUI.ON_ACCENT);
        b.setAllCaps(false);
        b.setContentDescription(SahlRT.text(label));
        b.setMinHeight(dp(c, SahlUI.TOUCH_MIN));
        b.setPadding(dp(c, 18), dp(c, 10), dp(c, 18), dp(c, 10));
        GradientDrawable bg = gradientDrawable(c, null, SahlUI.RADIUS_PILL);
        b.setBackground(new android.graphics.drawable.RippleDrawable(
                android.content.res.ColorStateList.valueOf(0x33FFFFFF),
                bg, null));
        roundedOutline(b, SahlUI.RADIUS_PILL);
        SahlUI.softShadow(b, Math.max(SahlUI.ELEVATION, 3f));
        Object icon = iconOrFn;
        final Object click = fn != null ? fn
                : (iconOrFn instanceof String ? null : iconOrFn);
        if (icon instanceof String
                && SahlIcons.PATHS.containsKey(SahlRT.text(icon))) {
            SahlUI.IconDrawable d = new SahlUI.IconDrawable(
                    SahlRT.text(icon), SahlUI.ON_ACCENT);
            int s = dp(c, 20);
            d.setBounds(0, 0, s, s);
            b.setCompoundDrawablesRelative(d, null, null, null);
            b.setCompoundDrawablePadding(dp(c, 10));
        }
        b.setOnClickListener(v -> {
            v.animate().scaleX(0.97f).scaleY(0.97f).setDuration(90)
                    .withEndAction(() -> v.animate().scaleX(1f).scaleY(1f)
                            .setDuration(140).start()).start();
            if (click != null) {
                try { SahlRT.callFn(click); }
                catch (Throwable e) {
                    SahlRT.print("خطأ: " + e.getMessage());
                }
            }
        });
        boolean inRow = parent instanceof LinearLayout
                && ((LinearLayout) parent).getOrientation()
                        == LinearLayout.HORIZONTAL;
        LinearLayout.LayoutParams p = inRow
                ? new LinearLayout.LayoutParams(0,
                        ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
                : SahlUI.lp(parent, 12);
        if (inRow) { p.setMarginStart(dp(c, 4)); p.setMarginEnd(dp(c, 4)); }
        parent.addView(b, p);
        SahlUI.enter(b, parent.getChildCount());
        return b;
    }

    /** زر_زجاجي("نص"، "icon"؟، دالة؟): زر زجاج سائل بلمعة وضغط ناعم. */
    public static android.widget.Button glassButton(ViewGroup parent,
                                                    Object label) {
        return glassButton(parent, label, null, null);
    }
    public static android.widget.Button glassButton(ViewGroup parent,
                                                    Object label,
                                                    Object iconOrFn) {
        return glassButton(parent, label, iconOrFn, null);
    }
    public static android.widget.Button glassButton(
            ViewGroup parent, Object label, Object iconOrFn,
            final Object fn) {
        Context c = parent.getContext();
        android.widget.Button b = new android.widget.Button(c);
        b.setText(SahlRT.text(label));
        b.setTextSize(14);
        b.setTypeface(SahlUI.font(true));
        b.setTextColor(SahlUI.TEXT);
        b.setAllCaps(false);
        b.setContentDescription(SahlRT.text(label));
        b.setMinHeight(dp(c, SahlUI.TOUCH_MIN));
        b.setPadding(dp(c, 18), dp(c, 10), dp(c, 18), dp(c, 10));
        LiquidGlassDrawable drawable = liquidDrawable(c, null);
        b.setBackground(new android.graphics.drawable.RippleDrawable(
                android.content.res.ColorStateList.valueOf(
                        withAlpha(SahlUI.ACCENT, 0.18f)), drawable, null));
        roundedOutline(b, SahlUI.RADIUS_PILL);
        SahlUI.softShadow(b, Math.max(SahlUI.ELEVATION, 3f));
        Object icon = iconOrFn;
        final Object click = fn != null ? fn
                : (iconOrFn instanceof String ? null : iconOrFn);
        if (icon instanceof String
                && SahlIcons.PATHS.containsKey(SahlRT.text(icon))) {
            SahlUI.IconDrawable d = new SahlUI.IconDrawable(
                    SahlRT.text(icon), SahlUI.TEXT);
            int s = dp(c, 20);
            d.setBounds(0, 0, s, s);
            b.setCompoundDrawablesRelative(d, null, null, null);
            b.setCompoundDrawablePadding(dp(c, 10));
        }
        animateSheen(b, drawable, null);
        b.setOnClickListener(v -> {
            v.animate().scaleX(0.97f).scaleY(0.97f).setDuration(90)
                    .withEndAction(() -> v.animate().scaleX(1f).scaleY(1f)
                            .setDuration(140).start()).start();
            if (click != null) {
                try { SahlRT.callFn(click); }
                catch (Throwable e) {
                    SahlRT.print("خطأ: " + e.getMessage());
                }
            }
        });
        boolean inRow = parent instanceof LinearLayout
                && ((LinearLayout) parent).getOrientation()
                        == LinearLayout.HORIZONTAL;
        LinearLayout.LayoutParams p = inRow
                ? new LinearLayout.LayoutParams(0,
                        ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
                : SahlUI.lp(parent, 12);
        if (inRow) { p.setMarginStart(dp(c, 4)); p.setMarginEnd(dp(c, 4)); }
        parent.addView(b, p);
        SahlUI.enter(b, parent.getChildCount());
        return b;
    }

    // ---------- حزم خطوط (assets/fonts) ----------
    private static final class FontStyleEntry {
        Typeface typeface;
        Float size;
        boolean bold;
        Float spacing;
    }
    private static final java.util.LinkedHashMap<String,
            java.util.LinkedHashMap<String, FontStyleEntry>> FONT_PACKS =
            new java.util.LinkedHashMap<>();
    private static String currentFontPackName = null;

    private static String canonFontStyle(String style) {
        switch (style == null ? "" : style.trim()) {
            case "عادي": case "نص": case "regular": case "body":
                return "عادي";
            case "عريض": case "bold": return "عريض";
            case "عنوان": case "title": case "heading": return "عنوان";
            case "كبير": case "display": return "كبير";
            case "تعليق": case "caption": return "تعليق";
            case "زر": case "button": return "زر";
            case "أحادي": case "احادي": case "mono": return "أحادي";
            default: return null;
        }
    }
    private static Typeface loadTypeface(String path) {
        Activity a = SahlRT.activity;
        if (a == null || path == null || path.trim().isEmpty()) return null;
        String p = path.trim();
        String[] tries = p.contains("/")
                ? new String[]{p, "assets/" + p}
                : new String[]{"fonts/" + p + ".ttf", "fonts/" + p + ".otf",
                        "fonts/" + p, p};
        for (String t : tries) {
            try {
                return Typeface.createFromAsset(a.getAssets(), t);
            } catch (Exception ignored) { }
        }
        return null;
    }
    private static void applyPackGlobals(
            java.util.Map<String, FontStyleEntry> styles) {
        FontStyleEntry regular = styles.get("عادي");
        FontStyleEntry bold = styles.get("عريض");
        if (regular != null && regular.typeface != null)
            SahlUI.FONT = regular.typeface;
        if (bold != null && bold.typeface != null)
            SahlUI.FONT_BOLD = bold.typeface;
        else if (regular != null && regular.typeface != null)
            SahlUI.FONT_BOLD = null;  // عريض مصنوع من العادي
    }

    /**
     * حزمة_خط("هادي"، {"عادي": "fonts/plex.ttf"،
     *   "عنوان": {"ملف": "fonts/kufi.ttf"، "حجم": 20}}):
     * تسجيل وتطبيق أنماط مسماة من assets/fonts. بيرجع قاموس
     * {اسم، مطبق، أنماط، محمل، مفقود} — ملف ناقص بيقع للبديل
     * الآمن (النمط العادي أو خط النظام) وبيتبلغ في «مفقود».
     * حزمة_خط("هادي") لوحدها بتعيد تطبيق حزمة مسجلة قبل كده.
     */
    public static Object fontPack(Object name) {
        String packName = SahlRT.text(name).trim();
        java.util.LinkedHashMap<String, FontStyleEntry> styles =
                FONT_PACKS.get(packName);
        Map<Object, Object> out = new java.util.LinkedHashMap<>();
        out.put("اسم", packName);
        if (styles == null) {
            out.put("مطبق", false);
            out.put("سبب", "حزمة خط «" + packName + "» مش مسجلة");
            return out;
        }
        currentFontPackName = packName;
        applyPackGlobals(styles);
        out.put("مطبق", true);
        out.put("أنماط", new java.util.ArrayList<>(styles.keySet()));
        return out;
    }
    public static Object fontPack(Object name, Object specObj) {
        String packName = SahlRT.text(name).trim();
        Map<Object, Object> out = new java.util.LinkedHashMap<>();
        out.put("اسم", packName);
        if (!(specObj instanceof Map) || ((Map<?, ?>) specObj).isEmpty()) {
            out.put("مطبق", false);
            out.put("سبب", "حزمة_خط محتاجة قاموس أنماط من assets/fonts");
            return out;
        }
        java.util.LinkedHashMap<String, FontStyleEntry> styles =
                new java.util.LinkedHashMap<>();
        java.util.List<Object> loaded = new java.util.ArrayList<>();
        java.util.List<Object> missing = new java.util.ArrayList<>();
        for (Map.Entry<?, ?> e : ((Map<?, ?>) specObj).entrySet()) {
            String canon = canonFontStyle(SahlRT.text(e.getKey()));
            if (canon == null) continue;
            FontStyleEntry entry = new FontStyleEntry();
            String path;
            if (e.getValue() instanceof Map) {
                Map<?, ?> m = (Map<?, ?>) e.getValue();
                path = SahlRT.text(specGet(m, "ملف", "file", "path"));
                Object size = specGet(m, "حجم", "size");
                if (size instanceof Number)
                    entry.size = Math.max(8f, Math.min(72f,
                            num(size, 15)));
                entry.bold = specBool(m, false, "عريض", "bold");
                Object spacing = specGet(m, "تباعد", "letter_spacing");
                if (spacing instanceof Number)
                    entry.spacing = num(spacing, 0);
            } else {
                path = SahlRT.text(e.getValue());
            }
            entry.typeface = loadTypeface(path);
            styles.put(canon, entry);
            if (entry.typeface != null) loaded.add(canon);
            else missing.add(canon);
        }
        FONT_PACKS.put(packName, styles);
        currentFontPackName = packName;
        applyPackGlobals(styles);
        out.put("مطبق", true);
        out.put("أنماط", new java.util.ArrayList<>(styles.keySet()));
        out.put("محمل", loaded);
        out.put("مفقود", missing);
        return out;
    }
    /** حزم_خطوط(): أسماء الحزم المسجلة. */
    public static Object fontPacks() {
        return new java.util.ArrayList<>(FONT_PACKS.keySet());
    }
    /** حزمة_الخط_الحالية(): اسم الحزمة المطبقة أو فاضي. */
    public static Object currentFontPack() {
        return currentFontPackName;
    }
    /**
     * طبق_خط(عنصر، "عنوان"): نمط مسمى من الحزمة الحالية على نص/زر،
     * ولو النمط أو ملفه ناقص بيقع للعادي ثم خط النظام (بديل آمن).
     */
    public static Object applyFontStyle(Object view, Object style) {
        if (!(view instanceof TextView)) return view;
        TextView t = (TextView) view;
        String canon = canonFontStyle(SahlRT.text(style));
        java.util.Map<String, FontStyleEntry> styles =
                currentFontPackName == null ? null
                        : FONT_PACKS.get(currentFontPackName);
        FontStyleEntry entry = styles == null || canon == null
                ? null : styles.get(canon);
        if (entry == null || entry.typeface == null)
            entry = styles == null ? null : styles.get("عادي");
        if (entry != null && entry.typeface != null) {
            t.setTypeface(entry.bold
                    ? Typeface.create(entry.typeface, Typeface.BOLD)
                    : entry.typeface);
            if (entry.size != null)
                t.setTextSize(entry.size * SahlUI.FONT_SCALE);
            if (entry.spacing != null)
                t.setLetterSpacing(entry.spacing);
        } else {
            t.setTypeface(SahlUI.font("عريض".equals(canon)
                    || "عنوان".equals(canon) || "كبير".equals(canon)));
        }
        return view;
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

    /** زجاجية { ... } / زجاجية(مواصفة) { ... }: زجاج سائل (موجة 13). */
    public static LinearLayout glass(ViewGroup parent) {
        return liquidGlass(parent, null);
    }
    public static LinearLayout glass(ViewGroup parent, Object spec) {
        return liquidGlass(parent, spec);
    }

    /** متدرجة { ... } / متدرجة({"ألوان":[...]}) { ... }: بطاقة متدرجة. */
    public static LinearLayout gradientCard(ViewGroup parent) {
        return gradientCard(parent, null);
    }
    public static LinearLayout gradientCard(ViewGroup parent, Object specObj) {
        Context c = parent.getContext();
        Map<?, ?> spec = specMap(specObj);
        float radius = specNum(spec, SahlUI.RADIUS + 6, 0, 999,
                "حواف", "radius");
        LinearLayout box = new LinearLayout(c);
        box.setOrientation(LinearLayout.VERTICAL);
        int pad = dp(c, specNum(spec, 22, 0, 64, "حشوة", "padding"));
        box.setPadding(pad, dp(c, 18), pad, dp(c, 22));
        box.setBackground(gradientDrawable(c, specObj, radius));
        roundedOutline(box, radius);
        SahlUI.softShadow(box, specNum(spec, SahlUI.ELEVATION_HIGH, 0, 32,
                "ظل", "shadow", "elevation"));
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

    /** شبكة 2 { أبناء } (موجة 1.1): شبكة كتلة بفجوة من التوكن. */
    public static GridLayout gridBlock(ViewGroup parent, Object columns,
                                       Object gapDp) {
        GridLayout g = grid(parent, columns);
        float gap = gapDp instanceof Number ? num(gapDp, SahlUI.GRID_GAP)
                : SahlUI.GRID_GAP;
        g.setTag(Math.max(0, Math.min(48, gap)));
        return g;
    }

    /** بعد أبناء الشبكة: أعمدة متساوية الوزن وفجوات منتظمة. */
    public static Object finishGrid(Object view, Object columns,
                                    Object gapDp) {
        if (!(view instanceof GridLayout)) return view;
        GridLayout g = (GridLayout) view;
        Context c = g.getContext();
        int cols = Math.max(1, Math.min(6, (int) num(columns, 2)));
        float gap = gapDp instanceof Number ? num(gapDp, SahlUI.GRID_GAP)
                : (g.getTag() instanceof Number
                        ? ((Number) g.getTag()).floatValue() : SahlUI.GRID_GAP);
        int half = dp(c, Math.max(0, Math.min(48, gap)) / 2f);
        g.setColumnCount(cols);
        for (int i = 0; i < g.getChildCount(); i++) {
            View child = g.getChildAt(i);
            GridLayout.LayoutParams p = new GridLayout.LayoutParams(
                    GridLayout.spec(i / cols),
                    GridLayout.spec(i % cols, 1f));
            p.width = 0;
            p.height = ViewGroup.LayoutParams.WRAP_CONTENT;
            p.setMargins(half, half, half, half);
            child.setLayoutParams(p);
        }
        return view;
    }

    /** مطلق 260 { أبناء } (موجة 1.1): حاوية وضع حر كتلة. */
    public static FrameLayout absoluteBlock(ViewGroup parent,
                                            Object heightDp) {
        FrameLayout f = absolute(parent, heightDp);
        GradientDrawable bg = SahlUI.rounded(
                SahlUI.SURFACE, SahlUI.RADIUS, parent.getContext());
        bg.setStroke(dp(parent.getContext(), SahlUI.BORDER_WIDTH),
                SahlUI.OUTLINE);
        f.setBackground(bg);
        f.setClipToOutline(true);
        return f;
    }

    /** بعد أبناء المطلق: أي ابن من غير وضع_مطلق ياخد موضع إطار سليم. */
    public static Object finishAbsolute(Object view) {
        if (!(view instanceof FrameLayout)) return view;
        FrameLayout f = (FrameLayout) view;
        for (int i = 0; i < f.getChildCount(); i++) {
            View child = f.getChildAt(i);
            if (!(child.getLayoutParams() instanceof FrameLayout.LayoutParams)) {
                ViewGroup.LayoutParams old = child.getLayoutParams();
                FrameLayout.LayoutParams p = new FrameLayout.LayoutParams(
                        old != null ? old.width
                                : ViewGroup.LayoutParams.WRAP_CONTENT,
                        old != null ? old.height
                                : ViewGroup.LayoutParams.WRAP_CONTENT);
                if (old instanceof ViewGroup.MarginLayoutParams) {
                    ViewGroup.MarginLayoutParams m =
                            (ViewGroup.MarginLayoutParams) old;
                    p.setMargins(m.leftMargin, m.topMargin,
                            m.rightMargin, m.bottomMargin);
                }
                child.setLayoutParams(p);
            }
        }
        return view;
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
        p.gravity = Gravity.TOP | Gravity.LEFT;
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
        // موجة 13: خصص(عنصر، {"تدرج": [...]}) / {"زجاج": صح|مواصفة}
        // / {"خط_نمط": "عنوان"} فوق التخصيص الأساسي
        Object grad = first(m, "تدرج", "gradient");
        Object glassSpec = first(m, "زجاج", "glass", "زجاج_سائل");
        if (glassSpec != null && SahlRT.truthy(glassSpec)) {
            applyLiquidGlass(v, glassSpec instanceof Map ? glassSpec : m);
        } else if (grad != null) {
            Object dir = first(m, "اتجاه_تدرج", "اتجاه", "direction");
            java.util.Map<Object, Object> gm =
                    new java.util.LinkedHashMap<>();
            if (grad instanceof Map) gm.putAll((Map<?, ?>) grad);
            else gm.put("ألوان", grad);
            if (dir != null) gm.put("اتجاه", dir);
            float r = num(first(m, "حواف", "radius"), SahlUI.RADIUS);
            v.setBackground(gradientDrawable(c, gm, r));
            roundedOutline(v, r);
        }
        Object bg = first(m, "خلفية", "background", "لون");
        Object fg = first(m, "نص", "color", "لون_نص");
        Object radius = first(m, "حواف", "radius");
        if (bg != null && grad == null && glassSpec == null) {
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
            Object fontStyleName = first(m, "خط_نمط", "font_style");
            if (fontStyleName != null)
                applyFontStyle(t, fontStyleName);
            Object align = first(m, "محاذاة", "align");
            if (align != null) {
                String a = SahlRT.text(align);
                t.setGravity(a.equals("وسط") ? Gravity.CENTER
                        : a.equals("يسار") ? Gravity.START : Gravity.END);
            }
        }
        Object shadow = first(m, "ظل", "shadow", "elevation");
        if (shadow != null) SahlUI.softShadow(v, num(shadow, 4));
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
