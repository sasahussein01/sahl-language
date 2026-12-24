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
import android.widget.FrameLayout;
import android.widget.EditText;
import android.widget.BaseAdapter;
import android.widget.LinearLayout;
import android.widget.ListView;
import android.widget.ScrollView;
import android.widget.TextView;

import java.util.ArrayList;
import java.util.List;

/**
 * Sahl UI: calm, global-product design system by default (0.6).
 * Warm neutrals, one muted accent, small elegant Arabic typography,
 * hairline borders, soft surfaces, restrained motion, RTL first.
 */
public final class SahlUI {
    private SahlUI() {}

    // ---- design tokens (Sage light) ----
    public static int BG = 0xFFFBFBF9;
    public static int SURFACE = 0xFFFFFFFF;
    public static int SURFACE_HIGH = 0xFFF1F1EE;
    public static int TEXT = 0xFF1B1B19;
    public static int TEXT_DIM = 0xFF6F6F6A;
    public static int OUTLINE = 0xFFE7E7E2;
    public static int ACCENT = 0xFF256B57;
    public static int ON_ACCENT = 0xFFFFFFFF;
    public static int ACCENT_SOFT = 0xFFE3EFE9;
    // ---- custom design tokens (توكن_تصميم) ----
    public static int GRAD_A = 0xFF256B57;
    public static int GRAD_B = 0xFF4E8A74;
    public static float RADIUS = 20f;
    // ---- توكنات مصقولة (موجة 1.1): مسافات/حواف/ظل/خط/حركة ----
    public static float SPACE_XS = 4f, SPACE_SM = 8f, SPACE_MD = 16f;
    public static float SPACE_LG = 24f, SPACE_XL = 32f;
    public static float GRID_GAP = 12f, PAGE_PADDING = 20f;
    public static float RADIUS_SM = 12f, RADIUS_LG = 28f;
    public static float ELEVATION = 2f, ELEVATION_HIGH = 6f;
    public static float BORDER_WIDTH = 1f, TOUCH_MIN = 48f;
    public static float TYPE_CAPTION = 12f, TYPE_BODY = 15f;
    public static float TYPE_TITLE = 16f, TYPE_DISPLAY = 23f;
    public static float LINE_HEIGHT = 1.5f;
    public static float MOTION_FAST = 140f, MOTION_NORMAL = 260f;
    public static float MOTION_SLOW = 420f, OPACITY_DISABLED = 0.38f;
    // ---- موجة 13: تدرج ثلاثي/زجاج سائل/ظلال وحواف أغنى ----
    public static int GRAD_C = 0xFF7FB894;
    public static float GRADIENT_ANGLE = 135f;
    public static float GLASS_OPACITY = 0.55f, GLASS_BLUR = 18f;
    public static float GLASS_HIGHLIGHT = 0.35f;
    public static float GLASS_BORDER_ALPHA = 0.55f, GLASS_RADIUS = 28f;
    public static float RADIUS_XL = 36f, RADIUS_PILL = 999f;
    public static float ELEVATION_LOW = 1f, SHADOW_SOFT = 10f;
    public static int SHADOW_COLOR = 0xFF1B1B19;
    public static float SHADOW_OPACITY = 0.18f, FONT_SCALE = 1f;
    private static final java.util.LinkedHashMap<String, Object> CUSTOM_TOKENS =
            new java.util.LinkedHashMap<>();
    public static Object customToken(String key) {
        return CUSTOM_TOKENS.get(key);
    }
    /** التوكنات المخصصة الحرة (أي اسم بره المعروف) لعرضها في توكنات_تصميم. */
    public static java.util.Map<String, Object> customTokens() {
        return new java.util.LinkedHashMap<>(CUSTOM_TOKENS);
    }
    /** ظل ناعم ملوّن (API 28+ للون الظل، والارتفاع نفسه شغال دايماً). */
    public static void softShadow(View v, float elevationDp) {
        v.setElevation(dp(v.getContext(), elevationDp));
        if (Build.VERSION.SDK_INT >= 28) {
            int a = Math.round(255f * Math.max(0f,
                    Math.min(1f, SHADOW_OPACITY)));
            int c = Color.argb(a, Color.red(SHADOW_COLOR),
                    Color.green(SHADOW_COLOR), Color.blue(SHADOW_COLOR));
            v.setOutlineAmbientShadowColor(c);
            v.setOutlineSpotShadowColor(c);
        }
    }
    private static float clampToken(Object value, float lo, float hi,
                                    float current) {
        if (!(value instanceof Number)) return current;
        return Math.max(lo, Math.min(hi, (float) SahlRT.num(value)));
    }
    public static Typeface FONT = null;
    public static Typeface FONT_BOLD = null;
    public static Typeface font(boolean bold) {
        if (bold && FONT_BOLD != null) return FONT_BOLD;
        if (FONT == null) return bold ? Typeface.DEFAULT_BOLD : Typeface.DEFAULT;
        return bold ? Typeface.create(FONT, Typeface.BOLD) : FONT;
    }
    /** توكن_تصميم("accent", "#123456") / ("radius", 32) — أي تصميم مخصص. */
    public static Object setToken(Object key, Object value) {
        String k = SahlRT.text(key).trim();
        // توكنات رقمية مصقولة (موجة 1.1) بحدود آمنة
        switch (k) {
            case "spacing_xs": case "مسافة_صغيرة_جدا":
                SPACE_XS = clampToken(value, 0, 64, SPACE_XS); return value;
            case "spacing_sm": case "مسافة_صغيرة":
                SPACE_SM = clampToken(value, 0, 64, SPACE_SM); return value;
            case "spacing_md": case "مسافة_متوسطة":
                SPACE_MD = clampToken(value, 0, 96, SPACE_MD); return value;
            case "spacing_lg": case "مسافة_كبيرة":
                SPACE_LG = clampToken(value, 0, 128, SPACE_LG); return value;
            case "spacing_xl": case "مسافة_كبيرة_جدا":
                SPACE_XL = clampToken(value, 0, 160, SPACE_XL); return value;
            case "grid_gap": case "فجوة_شبكة":
                GRID_GAP = clampToken(value, 0, 48, GRID_GAP); return value;
            case "page_padding": case "حشوة_الصفحة":
                PAGE_PADDING = clampToken(value, 0, 64, PAGE_PADDING); return value;
            case "radius_sm": case "حواف_صغيرة":
                RADIUS_SM = clampToken(value, 0, 64, RADIUS_SM); return value;
            case "radius": case "حواف":
                RADIUS = clampToken(value, 0, 64, RADIUS); return value;
            case "radius_lg": case "حواف_كبيرة":
                RADIUS_LG = clampToken(value, 0, 96, RADIUS_LG); return value;
            case "elevation": case "ظل":
                ELEVATION = clampToken(value, 0, 24, ELEVATION); return value;
            case "elevation_high": case "ظل_عالي":
                ELEVATION_HIGH = clampToken(value, 0, 32, ELEVATION_HIGH);
                return value;
            case "border_width": case "سمك_حدود":
                BORDER_WIDTH = clampToken(value, 0, 8, BORDER_WIDTH); return value;
            case "touch_min": case "لمس_أدنى":
                TOUCH_MIN = clampToken(value, 40, 72, TOUCH_MIN); return value;
            case "type_caption": case "خط_تعليق":
                TYPE_CAPTION = clampToken(value, 10, 20, TYPE_CAPTION); return value;
            case "type_body": case "خط_نص":
                TYPE_BODY = clampToken(value, 12, 24, TYPE_BODY); return value;
            case "type_title": case "خط_عنوان":
                TYPE_TITLE = clampToken(value, 13, 32, TYPE_TITLE); return value;
            case "type_display": case "خط_كبير":
                TYPE_DISPLAY = clampToken(value, 18, 48, TYPE_DISPLAY); return value;
            case "line_height": case "ارتفاع_سطر":
                LINE_HEIGHT = clampToken(value, 1f, 2.2f, LINE_HEIGHT); return value;
            case "motion_fast": case "حركة_سريعة":
                MOTION_FAST = clampToken(value, 0, 1000, MOTION_FAST); return value;
            case "motion_normal": case "حركة_عادية":
                MOTION_NORMAL = clampToken(value, 0, 1500, MOTION_NORMAL);
                return value;
            case "motion_slow": case "حركة_بطيئة":
                MOTION_SLOW = clampToken(value, 0, 2500, MOTION_SLOW); return value;
            case "opacity_disabled": case "شفافية_معطل":
                OPACITY_DISABLED = clampToken(value, 0, 1, OPACITY_DISABLED);
                return value;
            case "gradient_angle": case "زاوية_تدرج":
                GRADIENT_ANGLE = clampToken(value, 0, 360, GRADIENT_ANGLE);
                return value;
            case "glass_opacity": case "شفافية_زجاج":
                GLASS_OPACITY = clampToken(value, 0.05f, 0.95f, GLASS_OPACITY);
                return value;
            case "glass_blur": case "ضبابية_زجاج":
                GLASS_BLUR = clampToken(value, 0, 64, GLASS_BLUR);
                return value;
            case "glass_highlight": case "لمعة_زجاج":
                GLASS_HIGHLIGHT = clampToken(value, 0, 1, GLASS_HIGHLIGHT);
                return value;
            case "glass_border_alpha": case "شفافية_حدود_زجاج":
                GLASS_BORDER_ALPHA = clampToken(value, 0, 1,
                        GLASS_BORDER_ALPHA);
                return value;
            case "glass_radius": case "حواف_زجاج":
                GLASS_RADIUS = clampToken(value, 0, 96, GLASS_RADIUS);
                return value;
            case "radius_xl": case "حواف_كبيرة_جدا":
                RADIUS_XL = clampToken(value, 0, 128, RADIUS_XL);
                return value;
            case "radius_pill": case "حواف_كبسولة":
                RADIUS_PILL = clampToken(value, 0, 999, RADIUS_PILL);
                return value;
            case "elevation_low": case "ظل_خفيف":
                ELEVATION_LOW = clampToken(value, 0, 16, ELEVATION_LOW);
                return value;
            case "shadow_soft": case "ظل_ناعم":
                SHADOW_SOFT = clampToken(value, 0, 32, SHADOW_SOFT);
                return value;
            case "shadow_opacity": case "شفافية_ظل":
                SHADOW_OPACITY = clampToken(value, 0, 1, SHADOW_OPACITY);
                return value;
            case "font_scale": case "مقياس_خط":
                FONT_SCALE = clampToken(value, 0.8f, 1.4f, FONT_SCALE);
                return value;
            default: break;
        }
        int c = parseColor(value, ACCENT);
        switch (k) {
            case "accent": case "لون_اساسي": ACCENT = c; break;
            case "background": case "خلفية": BG = c; break;
            case "surface": case "سطح": SURFACE = c; break;
            case "surface_high": case "سطح_عالي": SURFACE_HIGH = c; break;
            case "text": case "نص": TEXT = c; break;
            case "text_dim": case "نص_خافت": TEXT_DIM = c; break;
            case "outline": case "حدود": OUTLINE = c; break;
            case "on_accent": case "على_الاساسي": ON_ACCENT = c; break;
            case "accent_soft": case "اساسي_ناعم": ACCENT_SOFT = c; break;
            case "gradient_a": case "تدرج_أ": case "تدرج_1": GRAD_A = c; break;
            case "gradient_b": case "تدرج_ب": case "تدرج_2": GRAD_B = c; break;
            case "gradient_c": case "تدرج_ج": case "تدرج_3": GRAD_C = c; break;
            case "shadow_color": case "لون_ظل": SHADOW_COLOR = c; break;
            default: CUSTOM_TOKENS.put(k, value); break;
        }
        return value;
    }

    // ---- حالة الواجهة: الجذر الحالي والصفحات (تنقل) ----
    private static LinearLayout rootView;
    private static LinearLayout bottomBarHost;
    private static TextView titleView;
    private static String appTitle = "";
    private static final java.util.LinkedHashMap<String, LinearLayout> PAGES =
            new java.util.LinkedHashMap<>();
    private static final java.util.ArrayList<String> NAV_STACK =
            new java.util.ArrayList<>();
    private static String currentPage = null;
    /** انتقال_صفحة (موجة 15): حركة ظهور الصفحة عند التنقل. */
    public static String pageTransitionKind = "ظهور";
    private static final java.util.ArrayList<Button> NAV_BUTTONS =
            new java.util.ArrayList<>();

    /** مكدس الحاويات: دالة مكون بتتنادى جوه صفحة/بطاقة بتضيف واجهتها هناك. */
    private static final java.util.ArrayDeque<ViewGroup> CONTAINER_STACK =
            new java.util.ArrayDeque<>();

    public static void pushContainer(ViewGroup container) {
        if (container != null) CONTAINER_STACK.push(container);
    }

    public static void popContainer() {
        if (!CONTAINER_STACK.isEmpty()) CONTAINER_STACK.pop();
    }

    /** جذر الشاشة الحالي — دوال المكونات بتضيف واجهتها هنا. */
    public static ViewGroup currentRoot() {
        ViewGroup top = CONTAINER_STACK.peek();
        return top != null ? top : rootView;
    }

    public static final class ThemeColors {
        final Object accent, background, surface, text;
        ThemeColors(Object a, Object b, Object s, Object t) {
            accent = a; background = b; surface = s; text = t;
        }
    }

    public static ThemeColors themeColors(Object accent, Object background,
                                          Object surface, Object text) {
        return new ThemeColors(accent, background, surface, text);
    }

    private static int parseColor(Object v, int fallback) {
        if (v == null) return fallback;
        try { return Color.parseColor(SahlRT.text(v)); }
        catch (Exception e) { return fallback; }
    }

    /** سمة هادية بالاسم (sage/night/sand/ocean) أو لون أساسي #RRGGBB أو ThemeColors. */
    public static void applyTheme(Object theme) {
        if (theme == null) return;
        // اختيار المستخدم المحفوظ (بدل_السمة) يكسب سمة الكود/المشروع
        if (theme instanceof String && !themeFallback) theme = SahlDev.savedThemeOr(theme);
        if (theme instanceof ThemeColors) {
            ThemeColors t = (ThemeColors) theme;
            ACCENT = parseColor(t.accent, ACCENT);
            BG = parseColor(t.background, BG);
            SURFACE = parseColor(t.surface, SURFACE);
            TEXT = parseColor(t.text, TEXT);
        } else {
            String name = SahlRT.text(theme);
            if (name.startsWith("#")) {
                ACCENT = parseColor(name, ACCENT);
            } else if (name.equals("dynamic") || name.equals("ديناميكي")
                    || name.equals("ألوان_النظام") || name.equals("الوان_النظام")
                    || name.equals("dynamic-dark") || name.equals("ديناميكي_داكن")
                    || name.equals("system") || name.equals("نظام")) {
                applyDynamicTheme(name);
            } else if (name.equals("night") || name.equals("ليلي")) {
                BG = 0xFF121613; SURFACE = 0xFF1C211D; SURFACE_HIGH = 0xFF262C27;
                TEXT = 0xFFE7EDE7; TEXT_DIM = 0xFFA7B3A8; OUTLINE = 0xFF333B34;
                ACCENT = 0xFF7FB894; ON_ACCENT = 0xFF0E2417; ACCENT_SOFT = 0xFF24382B;
            } else if (name.equals("mono-light") || name.equals("ابيض") || name.equals("أبيض")) {
                BG = 0xFFFFFFFF; SURFACE = 0xFFFFFFFF; SURFACE_HIGH = 0xFFF2F2F2;
                TEXT = 0xFF0A0A0A; TEXT_DIM = 0xFF5C5C5C; OUTLINE = 0xFFE3E3E3;
                ACCENT = 0xFF111111; ON_ACCENT = 0xFFFFFFFF; ACCENT_SOFT = 0xFFEEEEEE;
            } else if (name.equals("mono-dark") || name.equals("اسود") || name.equals("أسود")) {
                BG = 0xFF0A0A0A; SURFACE = 0xFF161616; SURFACE_HIGH = 0xFF232323;
                TEXT = 0xFFF5F5F5; TEXT_DIM = 0xFFA3A3A3; OUTLINE = 0xFF2E2E2E;
                ACCENT = 0xFFF5F5F5; ON_ACCENT = 0xFF0A0A0A; ACCENT_SOFT = 0xFF262626;
            } else if (name.equals("sand") || name.equals("رملي")) {
                BG = 0xFFF8F4EC; SURFACE = 0xFFFFFFFF; SURFACE_HIGH = 0xFFF0E8D8;
                TEXT = 0xFF211D16; TEXT_DIM = 0xFF6B6355; OUTLINE = 0xFFE7DCC8;
                ACCENT = 0xFF8A6D3B; ON_ACCENT = 0xFFFFFFFF; ACCENT_SOFT = 0xFFF3E7CF;
            } else if (name.equals("ocean") || name.equals("بحري")) {
                BG = 0xFFF2F7F8; SURFACE = 0xFFFFFFFF; SURFACE_HIGH = 0xFFE2EEF0;
                TEXT = 0xFF152226; TEXT_DIM = 0xFF52666C; OUTLINE = 0xFFD3E3E6;
                ACCENT = 0xFF2C6E7F; ON_ACCENT = 0xFFFFFFFF; ACCENT_SOFT = 0xFFD7EBEF;
            } else if (name.equals("calm-light") || name.equals("هادي_فاتح") || name.equals("aurora-light") || name.equals("نور") || name.equals("فاتح_مخصص")) {
                BG = 0xFFFBFBF9; SURFACE = 0xFFFFFFFF; SURFACE_HIGH = 0xFFF1F1EE;
                TEXT = 0xFF1B1B19; TEXT_DIM = 0xFF6F6F6A; OUTLINE = 0xFFE7E7E2;
                ACCENT = 0xFF256B57; ON_ACCENT = 0xFFFFFFFF; ACCENT_SOFT = 0xFFE3EFE9;
                GRAD_A = 0xFF256B57; GRAD_B = 0xFF4E8A74; RADIUS = 20f;
            } else if (name.equals("calm-dark") || name.equals("هادي_داكن") || name.equals("aurora-dark") || name.equals("نور_داكن") || name.equals("داكن_مخصص")) {
                BG = 0xFF101010; SURFACE = 0xFF1A1A19; SURFACE_HIGH = 0xFF262624;
                TEXT = 0xFFF2F2EF; TEXT_DIM = 0xFFA6A6A0; OUTLINE = 0xFF2E2E2B;
                ACCENT = 0xFF8FC7B0; ON_ACCENT = 0xFF0D2119; ACCENT_SOFT = 0xFF1E332B;
                GRAD_A = 0xFF3E7D66; GRAD_B = 0xFF5E9A81; RADIUS = 20f;
            } else { // calm / sage / هادي (الافتراضي)
                BG = 0xFFFBFBF9; SURFACE = 0xFFFFFFFF; SURFACE_HIGH = 0xFFF1F1EE;
                TEXT = 0xFF1B1B19; TEXT_DIM = 0xFF6F6F6A; OUTLINE = 0xFFE7E7E2;
                ACCENT = 0xFF256B57; ON_ACCENT = 0xFFFFFFFF; ACCENT_SOFT = 0xFFE3EFE9;
                GRAD_A = 0xFF256B57; GRAD_B = 0xFF4E8A74; RADIUS = 20f;
            }
        }
        if (rootView != null) {
            View parent = (View) rootView.getParent();
            if (parent != null) parent.setBackgroundColor(BG);
            if (titleView != null) titleView.setTextColor(TEXT);
            Activity a = SahlRT.activity;
            if (a != null) {
                a.getWindow().setStatusBarColor(BG);
                a.getWindow().setNavigationBarColor(BG);
            }
        }
    }

    /** يدعم_ألوان_النظام(): Material You dynamic color متاح من Android 12 (API 31). */
    public static Object supportsDynamicColor() {
        return Build.VERSION.SDK_INT >= 31;
    }
    /** الوضع_الداكن(): هل الخلفية الحالية داكنة؟ */
    public static Object isDarkMode() {
        double lum = 0.299 * Color.red(BG) + 0.587 * Color.green(BG)
                + 0.114 * Color.blue(BG);
        return lum < 128;
    }
    /** بدل_الوضع_الليلي(): تبديل فاتح/داكن مع الحفظ (بدل_السمة بيحفظ ويعيد الإنشاء). */
    public static Object toggleDarkMode() {
        return SahlDev.switchTheme((Boolean) isDarkMode() ? "calm-light" : "calm-dark");
    }
    /**
     * Material3 dynamic color: ألوان نظام Android 12+ الحقيقية
     * (system_accent1/neutral1) من غير مكتبة Material Components.
     * "نظام"/system: يتبع وضع الجهاز الليلي بألوان هادية.
     * لو API أقل من 31 أو مفيش Activity: يرجع للهادي الفاتح/الداكن بصراحة.
     */
    private static boolean themeFallback = false;
    private static void applyDynamicTheme(String name) {
        boolean wantDark = name.equals("dynamic-dark") || name.equals("ديناميكي_داكن");
        Activity a = SahlRT.activity;
        if (name.equals("system") || name.equals("نظام")) {
            int mode = a == null ? 0 : (a.getResources().getConfiguration().uiMode
                    & android.content.res.Configuration.UI_MODE_NIGHT_MASK);
            wantDark = mode == android.content.res.Configuration.UI_MODE_NIGHT_YES;
            if (Build.VERSION.SDK_INT < 31 || a == null) {
                themeFallback = true;
                try { applyTheme(wantDark ? "calm-dark" : "calm-light"); }
                finally { themeFallback = false; }
                return;
            }
        }
        if (Build.VERSION.SDK_INT < 31 || a == null) {
            // لا ألوان نظام قبل Android 12 — بديل هادي بنفس الروح
            themeFallback = true;
            try { applyTheme(wantDark ? "calm-dark" : "calm-light"); }
            finally { themeFallback = false; }
            return;
        }
        if (wantDark) {
            ACCENT = a.getColor(android.R.color.system_accent1_200);
            ON_ACCENT = a.getColor(android.R.color.system_accent1_800);
            ACCENT_SOFT = a.getColor(android.R.color.system_accent1_700);
            BG = a.getColor(android.R.color.system_neutral1_900);
            SURFACE = a.getColor(android.R.color.system_neutral1_800);
            SURFACE_HIGH = a.getColor(android.R.color.system_neutral1_700);
            TEXT = a.getColor(android.R.color.system_neutral1_50);
            TEXT_DIM = a.getColor(android.R.color.system_neutral2_200);
            OUTLINE = a.getColor(android.R.color.system_neutral2_700);
        } else {
            ACCENT = a.getColor(android.R.color.system_accent1_600);
            ON_ACCENT = a.getColor(android.R.color.system_accent1_0);
            ACCENT_SOFT = a.getColor(android.R.color.system_accent1_50);
            BG = a.getColor(android.R.color.system_neutral1_10);
            SURFACE = a.getColor(android.R.color.system_neutral1_0);
            SURFACE_HIGH = a.getColor(android.R.color.system_neutral1_50);
            TEXT = a.getColor(android.R.color.system_neutral1_900);
            TEXT_DIM = a.getColor(android.R.color.system_neutral2_700);
            OUTLINE = a.getColor(android.R.color.system_neutral2_100);
        }
        GRAD_A = ACCENT; GRAD_B = ACCENT_SOFT; RADIUS = 20f;
    }

    public static int dp(Context c, float v) {
        return (int) TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, v,
                c.getResources().getDisplayMetrics());
    }

    // ---------- إمكانية الوصول (accessibility) ----------
    /** وصف_وصول(عنصر, "نص"): وصف لقارئ الشاشة. */
    public static Object describe(Object view, Object text) {
        if (view instanceof View) {
            ((View) view).setContentDescription(SahlRT.text(text));
            ((View) view).setImportantForAccessibility(
                    View.IMPORTANT_FOR_ACCESSIBILITY_YES);
        }
        return view;
    }
    /** عنوان_وصول(عنصر): يعلم العنصر كعنوان لقارئ الشاشة (API 28+). */
    public static Object accessibilityHeading(Object view) {
        if (view instanceof View && Build.VERSION.SDK_INT >= 28)
            ((View) view).setAccessibilityHeading(true);
        return view;
    }
    static void a11y(View v, Object label) {
        if (label != null && !SahlRT.text(label).isEmpty())
            v.setContentDescription(SahlRT.text(label));
    }
    static void decorative(View v) {
        v.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
    }

    public static GradientDrawable rounded(int color, float radiusDp, Context c) {
        GradientDrawable g = new GradientDrawable();
        g.setColor(color);
        g.setCornerRadius(dp(c, radiusDp));
        return g;
    }

    /** هل المستخدم قافل الحركة من إعدادات الوصول؟ (مقياس مدة الأنيميشن صفر) */
    static boolean reducedMotion(Context c) {
        try {
            return android.provider.Settings.Global.getFloat(
                    c.getContentResolver(),
                    android.provider.Settings.Global.ANIMATOR_DURATION_SCALE,
                    1f) == 0f;
        } catch (Exception e) {
            return false;
        }
    }

    /** Entrance motion: fade + 12dp rise, staggered by child order. */
    public static void enter(View v, int index) {
        if (reducedMotion(v.getContext())) return;  // احترام تقليل الحركة
        v.setAlpha(0f);
        v.setTranslationY(dp(v.getContext(), 12));
        v.animate().alpha(1f).translationY(0f)
                .setDuration((long) MOTION_NORMAL).setStartDelay(Math.min(index * 40L, 320))
                .setInterpolator(new DecelerateInterpolator()).start();
    }

    /** عنوان فيه عربي أو فاضي = RTL؛ لاتيني بس = LTR. */
    static boolean isRtlTitle(String title) {
        if (title == null) return true;
        boolean latin = false;
        for (int i = 0; i < title.length(); i++) {
            char ch = title.charAt(i);
            if (ch >= 0x0590 && ch <= 0x08FF) return true;  // عربي/عبري
            if ((ch >= 'a' && ch <= 'z') || (ch >= 'A' && ch <= 'Z'))
                latin = true;
        }
        return !latin;
    }

    public static LinearLayout setup(Activity activity, Object title) {
        return setup(activity, title, null);
    }

    public static LinearLayout setup(Activity activity, Object title, Object theme) {
        SahlRT.activity = activity;
        applyTheme(SahlDev.savedThemeOr(theme));
        PAGES.clear(); NAV_STACK.clear(); NAV_ARGS_STACK.clear();
        NAV_ROUTES.clear(); navArgs = new java.util.LinkedHashMap<>();
        NAV_BUTTONS.clear(); currentPage = null;
        ALL_REGIONS.clear(); TRACKING.clear();
        SahlWave27.resetAll();  // حراس/روابط/نماذج/حقن موجة 27
        SahlRT.activity = activity;
        appTitle = title == null ? "" : SahlRT.text(title);
        if (Build.VERSION.SDK_INT >= 17) {
            // لغة معلنة/محفوظة (locales) اتجاهها يحكم: ar RTL وen
            // LTR؛ من غيرها RTL للعربي وLTR لو العنوان إنجليزي صريح
            String loc = SahlI18n.appliedLocale();
            boolean rtl = loc != null ? SahlI18n.isRtl(loc)
                    : isRtlTitle(appTitle);
            activity.getWindow().getDecorView().setLayoutDirection(
                    rtl ? View.LAYOUT_DIRECTION_RTL
                        : View.LAYOUT_DIRECTION_LTR);
        }
        activity.getWindow().setStatusBarColor(BG);
        activity.getWindow().setNavigationBarColor(BG);
        if (Build.VERSION.SDK_INT >= 23) {
            double lum = 0.299 * Color.red(BG) + 0.587 * Color.green(BG)
                    + 0.114 * Color.blue(BG);
            activity.getWindow().getDecorView().setSystemUiVisibility(
                    lum > 128 ? View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR : 0);
        }

        ScrollView scroll = new ScrollView(activity);
        scroll.setBackgroundColor(BG);
        scroll.setFillViewport(true);
        LinearLayout root = new LinearLayout(activity);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(dp(activity, 20), dp(activity, 22), dp(activity, 20), dp(activity, 104));
        scroll.addView(root, new ScrollView.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        FrameLayout frame = new FrameLayout(activity);
        frame.setBackgroundColor(BG);
        frame.addView(scroll, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        bottomBarHost = new LinearLayout(activity);
        bottomBarHost.setOrientation(LinearLayout.VERTICAL);
        FrameLayout.LayoutParams hostParams = new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        hostParams.gravity = Gravity.BOTTOM;
        frame.addView(bottomBarHost, hostParams);
        activity.setContentView(frame);
        rootView = root;
        titleView = null;
        if (title != null && !SahlRT.text(title).isEmpty()) {
            TextView t = new TextView(activity);
            titleView = t;
            t.setText(SahlRT.text(title));
            t.setTextSize(21);
            t.setTypeface(font(true));
            t.setTextColor(TEXT);
            root.addView(t);
            spacer(root, 4);
        }
        return root;
    }

    public static LinearLayout.LayoutParams lp(ViewGroup parent, int topDp) {
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        p.topMargin = dp(parent.getContext(), topDp);
        return p;
    }

    /** وضع_غامر(): إخفاء عنوان التطبيق وإلغاء حشوة الجذر (شاشات كاملة كالمحادثة). */
    public static Object immersive() {
        if (rootView != null) rootView.setPadding(0, 0, 0, 0);
        if (titleView != null) titleView.setVisibility(View.GONE);
        return true;
    }
    /** حشوة_صفحة(20): حشوة الحاوية الحالية. */
    public static Object pagePadding(Object dpValue) {
        ViewGroup root = currentRoot();
        if (root != null && root.getContext() != null) {
            int p = dp(root.getContext(),
                    dpValue instanceof Number ? (float) SahlRT.num(dpValue) : 20);
            root.setPadding(p, p, p, dp(root.getContext(), 110));
        }
        return dpValue;
    }

    public static TextView title(ViewGroup parent, Object text) {
        TextView t = new TextView(parent.getContext());
        t.setText(SahlRT.text(text));
        t.setTextSize(TYPE_TITLE);
        t.setTypeface(font(true));
        t.setTextColor(TEXT);
        t.setLineSpacing(0, Math.max(1.2f, LINE_HEIGHT - 0.1f));
        a11y(t, text); accessibilityHeading(t);
        parent.addView(t, lp(parent, 12));
        enter(t, parent.getChildCount());
        return t;
    }

    public static TextView subtitle(ViewGroup parent, Object text) {
        TextView t = new TextView(parent.getContext());
        t.setText(SahlRT.text(text));
        t.setTextSize(14);
        t.setTypeface(font(false));
        t.setTextColor(TEXT_DIM);
        t.setLineSpacing(0, 1.55f);
        parent.addView(t, lp(parent, 6));
        enter(t, parent.getChildCount());
        return t;
    }

    public static TextView textView(ViewGroup parent, Object text) {
        TextView t = new TextView(parent.getContext());
        t.setText(SahlRT.text(text));
        t.setTextSize(15);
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
        card.setPadding(dp(c, 16), dp(c, 14), dp(c, 16), dp(c, 16));
        GradientDrawable bg = rounded(SURFACE, RADIUS, c);
        bg.setStroke(dp(c, BORDER_WIDTH), OUTLINE);
        card.setBackground(bg);
        softShadow(card, ELEVATION);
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
        decorative(v);
        int h = heightDp instanceof Number ? (int) SahlRT.num(heightDp) : 16;
        parent.addView(v, new LinearLayout.LayoutParams(1, dp(parent.getContext(), h)));
        return v;
    }

    public interface Click { void run(); }

    public static Button button(ViewGroup parent, Object label, Object icon, final Click click) {
        Context c = parent.getContext();
        Button b = new Button(c);
        b.setText(SahlRT.text(label));
        b.setTextSize(14);
        b.setTypeface(font(true));
        b.setTextColor(ON_ACCENT);
        b.setAllCaps(false);
        a11y(b, label);
        b.setMinHeight(dp(c, 48));
        b.setPadding(dp(c, 18), dp(c, 10), dp(c, 18), dp(c, 10));
        GradientDrawable bg = rounded(ACCENT, 999, c);
        b.setBackground(new RippleDrawable(
                ColorStateList.valueOf(0x33FFFFFF), bg, null));
        softShadow(b, Math.max(ELEVATION_LOW, 2f));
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
        a11y(e, hint);
        e.setTextSize(15);
        e.setTextColor(TEXT);
        e.setHintTextColor(TEXT_DIM);
        e.setTypeface(font(false));
        e.setPadding(dp(c, 18), dp(c, 14), dp(c, 18), dp(c, 14));
        GradientDrawable bg = rounded(SURFACE_HIGH, 16, c);
        e.setBackground(bg);
        parent.addView(e, lp(parent, 12));
        enter(e, parent.getChildCount());
        return e;
    }

    public static Object inputValue(Object view) {
        return view instanceof EditText ? ((EditText) view).getText().toString() : "";
    }

    /** حقل_سري: حقل إدخال مقنّع لكلمات السر ومفاتيح API. */
    public static EditText secretInput(ViewGroup parent, Object hint) {
        EditText e = input(parent, hint);
        e.setInputType(android.text.InputType.TYPE_CLASS_TEXT
                | android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD);
        e.setTransformationMethod(
                android.text.method.PasswordTransformationMethod
                        .getInstance());
        return e;
    }

    /** عين_قيمة_حقل(حقل، نص): تعيين/مسح قيمة حقل إدخال. */
    public static Object setInputValue(Object view, Object value) {
        if (view instanceof EditText) {
            EditText e = (EditText) view;
            e.post(() -> e.setText(SahlRT.text(value)));
        }
        return value;
    }

    public static View icon(ViewGroup parent, Object name, Object sizeDp) {
        Context c = parent.getContext();
        IconView v = new IconView(c, SahlRT.text(name), ACCENT);
        a11y(v, SahlRT.text(name).replace('_', ' '));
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
        bar.setContentDescription("تقدم " + clampPercent(percent) + "٪");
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
            bar.setContentDescription("تقدم " + target + "٪");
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
        a11y(sw, label);
        sw.setMinHeight(dp(c, 48));
        sw.setTextSize(15);
        sw.setTextColor(TEXT);
        sw.setPadding(dp(c, 8), dp(c, 12), dp(c, 8), dp(c, 12));
        parent.addView(sw, lp(parent, 10));
        enter(sw, parent.getChildCount());
        return sw;
    }

    /** عين_قيمة_مفتاح(م، صح/غلط): ضبط حالة المفتاح برمجياً. */
    public static Object setToggleValue(Object view, Object value) {
        if (view instanceof android.widget.Switch) {
            android.widget.Switch sw = (android.widget.Switch) view;
            boolean v = SahlRT.truthy(value);
            sw.post(() -> sw.setChecked(v));
        }
        return value;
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

    // ---------- حركة (حرك "ظهور" { ... }) ----------
    public static LinearLayout animated(ViewGroup parent, Object kind) {
        LinearLayout box = column(parent);
        animate(box, kind);
        return box;
    }

    public static void animate(final View v, Object kind) {
        String k = kind == null ? "ظهور" : SahlRT.text(kind);
        v.post(() -> {
            if (k.equals("انزلاق") || k.equals("slide")) {
                v.setAlpha(0f); v.setTranslationY(dp(v.getContext(), 36));
                v.animate().alpha(1f).translationY(0f).setDuration(380).start();
            } else if (k.equals("نبض") || k.equals("pulse")) {
                v.animate().scaleX(1.04f).scaleY(1.04f).setDuration(220)
                        .withEndAction(() -> v.animate().scaleX(1f).scaleY(1f)
                                .setDuration(220).start()).start();
            } else if (k.equals("تكبير") || k.equals("zoom")) {
                v.setAlpha(0f); v.setScaleX(0.92f); v.setScaleY(0.92f);
                v.animate().alpha(1f).scaleX(1f).scaleY(1f).setDuration(340).start();
            } else if (k.equals("دوران") || k.equals("rotate")) {
                v.setRotation(0f);
                v.animate().rotation(360f).setDuration(560)
                        .withEndAction(() -> v.setRotation(0f)).start();
            } else if (k.equals("اهتزاز") || k.equals("shake")) {
                android.animation.ObjectAnimator.ofFloat(v, "translationX",
                        0, -10, 10, -8, 8, -4, 4, 0).setDuration(420).start();
            } else { // ظهور / fade
                v.setAlpha(0f); v.setTranslationY(dp(v.getContext(), 14));
                v.animate().alpha(1f).translationY(0f).setDuration(320).start();
            }
        });
    }

    // ---------- صفحات وتنقل ----------
    /** صفحة "الاسم" ايقونة "home" { ... }: حاوية شاشة مسجلة للتنقل. */
    public static LinearLayout page(ViewGroup parent, Object name, Object icon) {
        LinearLayout p = new LinearLayout(parent.getContext());
        p.setOrientation(LinearLayout.VERTICAL);
        parent.addView(p, lp(parent, 4));
        String key = SahlRT.text(name);
        p.setContentDescription(key);
        PAGES.put(key, p);
        if (currentPage == null) {
            currentPage = key;
            p.setVisibility(View.VISIBLE);
        } else {
            p.setVisibility(View.GONE);
        }
        return p;
    }

    private static final int NAV_STACK_MAX = 50;
    // معاملات تنقل مكتوبة النوع (wave7): عرف_مسار/تنقل_مع/معامل_تنقل
    private static final java.util.ArrayList<java.util.Map<String, Object>>
            NAV_ARGS_STACK = new java.util.ArrayList<>();
    private static java.util.Map<String, Object> navArgs =
            new java.util.LinkedHashMap<>();
    private static final java.util.LinkedHashMap<String,
            java.util.Map<String, String>> NAV_ROUTES =
            new java.util.LinkedHashMap<>();

    private static void navPushCurrent() {
        NAV_STACK.add(currentPage);
        NAV_ARGS_STACK.add(new java.util.LinkedHashMap<>(navArgs));
        while (NAV_STACK.size() > NAV_STACK_MAX) {
            NAV_STACK.remove(0);
            if (!NAV_ARGS_STACK.isEmpty()) NAV_ARGS_STACK.remove(0);
        }
    }

    private static void navTrimTo(int existing) {
        java.util.Map<String, Object> restored =
                existing < NAV_ARGS_STACK.size()
                        ? NAV_ARGS_STACK.get(existing)
                        : new java.util.LinkedHashMap<>();
        while (NAV_STACK.size() > existing)
            NAV_STACK.remove(NAV_STACK.size() - 1);
        while (NAV_ARGS_STACK.size() > existing)
            NAV_ARGS_STACK.remove(NAV_ARGS_STACK.size() - 1);
        navArgs = new java.util.LinkedHashMap<>(restored);
    }

    /**
     * تنقل "الاسم": إظهار صفحة وإخفاء الباقي + تحديث العنوان.
     * مكدس رجوع حقيقي: نفس الصفحة متتكررش، ولو الهدف موجود أصلاً في
     * المكدس بنرجع له (pop-to) بدل ما المكدس يكبر للأبد من شريط التنقل،
     * وسقف 50 خطوة. زر رجوع الجهاز بيستخدم نفس المكدس (handleBack).
     * المعاملات: التنقل العادي بيصفرها (أو يستعيدها عند pop-to).
     */
    public static void navigate(Object name) {
        String key = SahlRT.text(name);
        if (!PAGES.containsKey(key)) { toast("مفيش صفحة اسمها " + key); return; }
        if (key.equals(currentPage)) return;
        String from = currentPage;
        if (SahlWave27.guardGate(from, key, null, "تنقل") != null) return;
        int existing = NAV_STACK.lastIndexOf(key);
        if (existing >= 0) {
            navTrimTo(existing);
        } else if (currentPage != null) {
            navPushCurrent();
            navArgs = new java.util.LinkedHashMap<>();
        } else {
            navArgs = new java.util.LinkedHashMap<>();
        }
        showPage(key);
        SahlWave27.recordNav(from, key, "تنقل");
    }

    /** مواصفة معاملات مسار لصفحة (لتحويل أنواع الرابط العميق). */
    static java.util.Map<String, String> navRouteSpec(String page) {
        return NAV_ROUTES.get(page);
    }

    private static String navArgKind(String typeName) {
        String base = typeName.replace("؟", "").replace("?", "").trim();
        switch (base) {
            case "رقم": case "number": return "number";
            case "نص": case "string": return "string";
            case "منطقي": case "boolean": return "boolean";
            case "قائمة": case "list": return "list";
            case "قاموس": case "dict": return "dict";
            case "اي": case "أي": case "any": return "any";
            default: return null;
        }
    }

    private static boolean navTypeOk(Object value, String kind) {
        switch (kind) {
            case "any": return true;
            case "number": return value instanceof Number;
            case "string": return value instanceof String;
            case "boolean": return value instanceof Boolean;
            case "list": return value instanceof java.util.List;
            case "dict": return value instanceof java.util.Map;
            default: return false;
        }
    }

    /** عرف_مسار("تفاصيل"، {"معرف": "رقم"، "اسم": "نص؟"}): تعريف
     *  معاملات صفحة بأنواعها (؟ = اختياري) لفحص تنقل_مع. */
    public static Object defineRoute(Object... a) {
        if (a.length != 2)
            throw new RuntimeException("الدالة «عرف_مسار» بتاخد 2 قيمة، جالها "
                    + a.length);
        String page = SahlRT.text(a[0]);
        if (!(a[1] instanceof java.util.Map))
            throw new RuntimeException("عرف_مسار مستنية قاموس أنواع: "
                    + "عرف_مسار(\"تفاصيل\"، {\"معرف\": \"رقم\"، \"اسم\": \"نص؟\"})");
        java.util.Map<String, String> spec = new java.util.LinkedHashMap<>();
        for (java.util.Map.Entry<?, ?> e
                : ((java.util.Map<?, ?>) a[1]).entrySet()) {
            String typeName = SahlRT.text(e.getValue());
            if (navArgKind(typeName) == null)
                throw new RuntimeException("نوع معامل تنقل مش معروف «"
                        + typeName + "» — المتاح: رقم/نص/منطقي/قائمة/"
                        + "قاموس/اي (و؟ للاختياري)");
            spec.put(SahlRT.text(e.getKey()), typeName);
        }
        NAV_ROUTES.put(page, spec);
        return true;
    }

    /** تنقل_مع("تفاصيل"، {"معرف": 5}): تنقل بمعاملات مفحوصة النوع
     *  ضد عرف_مسار (ناقص/زائد/نوع غلط = خطأ عربي). */
    public static Object navigateWith(Object... a) {
        if (a.length < 1 || a.length > 2)
            throw new RuntimeException("الدالة «تنقل_مع» بتاخد من 1 لـ 2 "
                    + "قيمة، جالها " + a.length);
        String key = SahlRT.text(a[0]);
        java.util.Map<String, Object> args = new java.util.LinkedHashMap<>();
        if (a.length > 1 && a[1] != null) {
            if (!(a[1] instanceof java.util.Map))
                throw new RuntimeException("تنقل_مع مستنية قاموس معاملات: "
                        + "تنقل_مع(\"تفاصيل\"، {\"معرف\": 5})");
            for (java.util.Map.Entry<?, ?> e
                    : ((java.util.Map<?, ?>) a[1]).entrySet())
                args.put(SahlRT.text(e.getKey()), e.getValue());
        }
        java.util.Map<String, String> spec = NAV_ROUTES.get(key);
        if (spec != null) {
            for (String argKey : args.keySet())
                if (!spec.containsKey(argKey))
                    throw new RuntimeException("معامل تنقل مش معرف «"
                            + argKey + "» لصفحة «" + key + "» — المعرف: "
                            + (spec.isEmpty() ? "مفيش"
                                    : String.join("، ", spec.keySet())));
            for (java.util.Map.Entry<String, String> e : spec.entrySet()) {
                String typeName = e.getValue();
                boolean optional = typeName.endsWith("؟")
                        || typeName.endsWith("?");
                if (!args.containsKey(e.getKey())) {
                    if (!optional)
                        throw new RuntimeException("معامل تنقل إجباري ناقص «"
                                + e.getKey() + "» (" + typeName
                                + ") لصفحة «" + key + "»");
                } else if (!navTypeOk(args.get(e.getKey()),
                        navArgKind(typeName))) {
                    throw new RuntimeException("معامل التنقل «" + e.getKey()
                            + "» لصفحة «" + key + "» لازم يكون " + typeName
                            + "، جاله " + SahlRT.typeOf(args.get(e.getKey())));
                }
            }
        }
        if (!PAGES.containsKey(key))
            throw new RuntimeException("مفيش صفحة اسمها «" + key + "»");
        if (key.equals(currentPage)) {
            navArgs = args;
            return true;
        }
        String from = currentPage;
        Boolean gated = SahlWave27.guardGate(from, key, args, "تنقل_مع");
        if (gated != null) return gated;
        int existing = NAV_STACK.lastIndexOf(key);
        if (existing >= 0) {
            while (NAV_STACK.size() > existing)
                NAV_STACK.remove(NAV_STACK.size() - 1);
            while (NAV_ARGS_STACK.size() > existing)
                NAV_ARGS_STACK.remove(NAV_ARGS_STACK.size() - 1);
        } else if (currentPage != null) {
            navPushCurrent();
        }
        navArgs = args;
        showPage(key);
        SahlWave27.recordNav(from, key, "تنقل_مع");
        return true;
    }

    /** معاملات_التنقل(): قاموس معاملات الصفحة الحالية (نسخة). */
    public static Object navArgs() {
        return new java.util.LinkedHashMap<>(navArgs);
    }

    /** معامل_تنقل("معرف"، افتراضي؟) */
    public static Object navArg(Object... a) {
        if (a.length < 1 || a.length > 2)
            throw new RuntimeException("الدالة «معامل_تنقل» بتاخد من 1 لـ 2 "
                    + "قيمة، جالها " + a.length);
        String key = SahlRT.text(a[0]);
        return navArgs.containsKey(key) ? navArgs.get(key)
                : (a.length > 1 ? a[1] : null);
    }

    /** تنقل_بدون_رجوع "الاسم": استبدال الصفحة الحالية من غير دفعها في المكدس. */
    public static void navigateReplace(Object name) {
        String key = SahlRT.text(name);
        if (!PAGES.containsKey(key)) { toast("مفيش صفحة اسمها " + key); return; }
        String from = currentPage;
        if (SahlWave27.guardGate(from, key, null, "بدون_رجوع") != null) return;
        int idx = NAV_STACK.indexOf(key);
        while (idx >= 0) {
            NAV_STACK.remove(idx);
            if (idx < NAV_ARGS_STACK.size()) NAV_ARGS_STACK.remove(idx);
            idx = NAV_STACK.indexOf(key);
        }
        navArgs = new java.util.LinkedHashMap<>();
        showPage(key);
        SahlWave27.recordNav(from, key, "بدون_رجوع");
    }

    /** ارجع: الصفحة السابقة في مكدس التنقل (بمعاملاتها). */
    public static Object back() {
        if (NAV_STACK.isEmpty()) return false;
        String from = currentPage;
        Boolean gated = SahlWave27.guardGate(
                from, NAV_STACK.get(NAV_STACK.size() - 1), null, "رجوع");
        if (gated != null) return gated;
        String target = NAV_STACK.remove(NAV_STACK.size() - 1);
        navArgs = NAV_ARGS_STACK.isEmpty()
                ? new java.util.LinkedHashMap<>()
                : NAV_ARGS_STACK.remove(NAV_ARGS_STACK.size() - 1);
        showPage(target);
        SahlWave27.recordNav(from, target, "رجوع");
        return true;
    }

    /** ارجع_لـ "الاسم": رجوع لصفحة معينة في المكدس (أو لها مباشرة لو مش فيه). */
    public static Object backTo(Object name) {
        String key = SahlRT.text(name);
        if (!PAGES.containsKey(key)) { toast("مفيش صفحة اسمها " + key); return false; }
        String from = currentPage;
        Boolean gated = SahlWave27.guardGate(from, key, null, "رجوع_لـ");
        if (gated != null) return gated;
        int existing = NAV_STACK.lastIndexOf(key);
        if (existing >= 0) {
            navTrimTo(existing);
        } else {
            NAV_STACK.clear();
            NAV_ARGS_STACK.clear();
            navArgs = new java.util.LinkedHashMap<>();
        }
        showPage(key);
        SahlWave27.recordNav(from, key, "رجوع_لـ");
        return true;
    }

    /** الصفحة_الحالية() / عمق_التنقل() / امسح_مكدس_التنقل() */
    public static Object currentPageName() { return currentPage == null ? "" : currentPage; }
    public static Object navDepth() { return (long) NAV_STACK.size(); }
    public static Object clearNavStack() {
        NAV_STACK.clear(); NAV_ARGS_STACK.clear(); return true;
    }

    /** زر رجوع الجهاز: صح لو المكدس اتعامل معاه، غلط لو التطبيق يقفل. */
    public static boolean handleBack() {
        return Boolean.TRUE.equals(back());
    }

    private static void showPage(String key) {
        for (java.util.Map.Entry<String, LinearLayout> e : PAGES.entrySet())
            e.getValue().setVisibility(e.getKey().equals(key) ? View.VISIBLE : View.GONE);
        LinearLayout target = PAGES.get(key);
        if (target != null && !"بدون".equals(pageTransitionKind)
                && !"none".equals(pageTransitionKind))
            animate(target, pageTransitionKind);
        currentPage = key;
        if (titleView != null)
            titleView.setText(appTitle.isEmpty() ? key : appTitle + " — " + key);
        if (target != null && Build.VERSION.SDK_INT >= 16)
            target.announceForAccessibility(key);
        for (Button b : NAV_BUTTONS) {
            boolean active = key.equals(b.getTag());
            b.setSelected(active);
            b.setTextColor(active ? ACCENT : TEXT_DIM);
            b.setBackground(rounded(active ? ACCENT_SOFT : Color.TRANSPARENT, 999, b.getContext()));
        }
    }

    private static LinearLayout navBar(ViewGroup parent, Object[] labels,
                                       Object[] icons, boolean bottom) {
        Context c = parent.getContext();
        LinearLayout bar = new LinearLayout(c);
        bar.setOrientation(LinearLayout.HORIZONTAL);
        bar.setGravity(Gravity.CENTER);
        bar.setPadding(dp(c, 8), dp(c, 8), dp(c, 8), dp(c, 8));
        GradientDrawable bg = rounded(SURFACE, 28, c);
        bg.setStroke(dp(c, 1), OUTLINE);
        bar.setBackground(bg);
        bar.setElevation(dp(c, 2));
        parent.addView(bar, lp(parent, bottom ? 20 : 12));
        for (int i = 0; i < labels.length; i++) {
            final String label = SahlRT.text(labels[i]);
            Button b = new Button(c);
            b.setText(label);
            b.setContentDescription(label);
            b.setTag(label);
            b.setTextSize(13);
            b.setAllCaps(false);
            b.setMinHeight(dp(c, 48));
            Object icon = icons != null && i < icons.length ? icons[i] : null;
            if (icon != null && SahlIcons.PATHS.containsKey(SahlRT.text(icon))) {
                IconDrawable d = new IconDrawable(SahlRT.text(icon), ACCENT);
                int s = dp(c, 20);
                d.setBounds(0, 0, s, s);
                b.setCompoundDrawablesRelative(null, d, null, null);
                b.setCompoundDrawablePadding(dp(c, 2));
            }
            boolean active = label.equals(currentPage);
            b.setTextColor(active ? ACCENT : TEXT_DIM);
            b.setBackground(rounded(active ? ACCENT_SOFT : Color.TRANSPARENT, 999, c));
            b.setOnClickListener(v -> navigate(label));
            LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(
                    0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
            p.setMarginStart(dp(c, 3)); p.setMarginEnd(dp(c, 3));
            bar.addView(b, p);
            NAV_BUTTONS.add(b);
        }
        return bar;
    }

    /** شريط_تنقل { عنصر_تنقل ... }: شريط تنقل سفلي. */
    public static LinearLayout bottomNav(ViewGroup parent, Object[] labels, Object[] icons) {
        // شريط سفلي ثابت تحت الشاشة، مش جزء من المحتوى القابل للتمرير
        ViewGroup host = bottomBarHost != null ? bottomBarHost : parent;
        return navBar(host, labels, icons, true);
    }

    /** تبويبات { عنصر_تنقل ... }: تبويبات علوية. */
    public static LinearLayout tabs(ViewGroup parent, Object[] labels, Object[] icons) {
        return navBar(parent, labels, icons, false);
    }

    /** درج { ... }: زر قائمة يفتح لوحة جانبية منزلقة فوق المحتوى. */
    public static LinearLayout drawer(ViewGroup parent) {
        Context c = parent.getContext();
        final LinearLayout panel = new LinearLayout(c);
        panel.setOrientation(LinearLayout.VERTICAL);
        panel.setPadding(dp(c, 18), dp(c, 16), dp(c, 18), dp(c, 18));
        GradientDrawable bg = rounded(SURFACE, 20, c);
        bg.setStroke(dp(c, 1), OUTLINE);
        panel.setBackground(bg);
        panel.setElevation(dp(c, 6));
        panel.setVisibility(View.GONE);
        Button menu = button(parent, "القائمة", "menu", () -> {
            boolean show = panel.getVisibility() != View.VISIBLE;
            panel.setVisibility(show ? View.VISIBLE : View.GONE);
            if (show) animate(panel, "انزلاق");
        });
        menu.setTextColor(ON_ACCENT);
        parent.addView(panel, lp(parent, 10));
        return panel;
    }

    // ---------- حوارات ----------
    /** حوار "عنوان" "نص" { زر ... }: حوار Material مستدير. */
    public static void dialog(Object title, Object text, Object[] labels, Click[] actions) {
        showDialog(title, text, labels, actions);
    }

    /** تأكيد "عنوان" "نص" { زر ... }: حوار تأكيد (أزرار افتراضية لو مفيش). */
    public static void confirm(Object title, Object text, Object[] labels, Click[] actions) {
        if (labels == null || labels.length == 0) {
            labels = new Object[]{"تمام", "إلغاء"};
            actions = new Click[]{null, null};
        }
        showDialog(title, text, labels, actions);
    }

    private static void showDialog(Object title, Object text, Object[] labels, Click[] actions) {
        Activity a = SahlRT.activity;
        if (a == null) return;
        a.runOnUiThread(() -> {
            android.app.Dialog d = new android.app.Dialog(a);
            LinearLayout box = new LinearLayout(a);
            box.setOrientation(LinearLayout.VERTICAL);
            box.setPadding(dp(a, 24), dp(a, 22), dp(a, 24), dp(a, 18));
            box.setBackground(rounded(SURFACE, 28, a));
            TextView t = new TextView(a);
            t.setText(SahlRT.text(title));
            t.setTextSize(19); t.setTypeface(font(true)); t.setTextColor(TEXT);
            a11y(t, title); accessibilityHeading(t);
            box.addView(t);
            if (text != null && !SahlRT.text(text).isEmpty()) {
                TextView body = new TextView(a);
                body.setText(SahlRT.text(text));
                body.setTextSize(15); body.setTextColor(TEXT_DIM);
                body.setLineSpacing(0, 1.5f);
                LinearLayout.LayoutParams p = lp(box, 8);
                box.addView(body, p);
            }
            if (labels != null) {
                for (int i = 0; i < labels.length; i++) {
                    final Click action = actions != null && i < actions.length ? actions[i] : null;
                    button(box, labels[i], null, () -> {
                        d.dismiss();
                        if (action != null) action.run();
                    });
                }
            }
            d.setContentView(box);
            if (d.getWindow() != null) {
                d.getWindow().setBackgroundDrawable(
                        new android.graphics.drawable.ColorDrawable(Color.TRANSPARENT));
                d.getWindow().setLayout(
                        (int) (a.getResources().getDisplayMetrics().widthPixels * 0.88),
                        ViewGroup.LayoutParams.WRAP_CONTENT);
            }
            d.show();
            animate(box, "تكبير");
        });
    }

    /** شيت "عنوان" { ... }: زر يفتح ورقة سفلية فيها المحتوى. */
    public static LinearLayout sheet(ViewGroup parent, Object title) {
        Context c = parent.getContext();
        final LinearLayout panel = new LinearLayout(c);
        panel.setOrientation(LinearLayout.VERTICAL);
        panel.setPadding(dp(c, 20), dp(c, 14), dp(c, 20), dp(c, 24));
        GradientDrawable bg = rounded(SURFACE, 28, c);
        bg.setStroke(dp(c, 1), OUTLINE);
        panel.setBackground(bg);
        panel.setElevation(dp(c, 6));
        panel.setVisibility(View.GONE);
        TextView handle = new TextView(c);
        handle.setText(SahlRT.text(title));
        handle.setTextSize(17); handle.setTypeface(font(true));
        handle.setTextColor(TEXT); handle.setGravity(Gravity.CENTER);
        panel.addView(handle, lp(panel, 4));
        button(parent, title, "expand_more", () -> {
            boolean show = panel.getVisibility() != View.VISIBLE;
            panel.setVisibility(show ? View.VISIBLE : View.GONE);
            if (show) animate(panel, "انزلاق");
        });
        parent.addView(panel, lp(parent, 10));
        return panel;
    }

    /** تنبيه "نص": رسالة سريعة (toast). */
    public static void toast(Object text) {
        Activity a = SahlRT.activity;
        if (a == null) return;
        String msg = SahlRT.text(text);
        a.runOnUiThread(() -> android.widget.Toast.makeText(
                a, msg, android.widget.Toast.LENGTH_SHORT).show());
    }

    // ---------- مكونات ----------
    /** قائمة { عنصر_قائمة ... }: حاوية قائمة مستديرة. */
    public static LinearLayout listView(ViewGroup parent) {
        Context c = parent.getContext();
        LinearLayout list = new LinearLayout(c);
        list.setOrientation(LinearLayout.VERTICAL);
        list.setPadding(dp(c, 8), dp(c, 6), dp(c, 8), dp(c, 6));
        GradientDrawable bg = rounded(SURFACE, 24, c);
        bg.setStroke(dp(c, 1), OUTLINE);
        list.setBackground(bg);
        parent.addView(list, lp(parent, 12));
        return list;
    }

    /** عنصر_قائمة "نص" ايقونة "x" { ... }: صف قابل للضغط بأيقونة. */
    public static Button listItem(ViewGroup parent, Object label, Object icon, final Click click) {
        Context c = parent.getContext();
        Button b = new Button(c);
        b.setText(SahlRT.text(label));
        b.setTextSize(15);
        b.setTypeface(font(false));
        b.setTextColor(TEXT);
        b.setAllCaps(false);
        a11y(b, label);
        b.setGravity(Gravity.CENTER_VERTICAL | Gravity.START);
        b.setMinHeight(dp(c, 52));
        b.setPadding(dp(c, 16), dp(c, 12), dp(c, 16), dp(c, 12));
        b.setBackground(new RippleDrawable(ColorStateList.valueOf(ACCENT_SOFT),
                rounded(SURFACE, 18, c), null));
        if (icon != null && SahlIcons.PATHS.containsKey(SahlRT.text(icon))) {
            IconDrawable d = new IconDrawable(SahlRT.text(icon), ACCENT);
            int s = dp(c, 22);
            d.setBounds(0, 0, s, s);
            b.setCompoundDrawablesRelative(d, null, null, null);
            b.setCompoundDrawablePadding(dp(c, 12));
        }
        b.setOnClickListener(v -> {
            if (click != null) {
                try { click.run(); }
                catch (Throwable e) { SahlRT.print("خطأ: " + e.getMessage()); }
            }
        });
        parent.addView(b, lp(parent, 6));
        enter(b, parent.getChildCount());
        return b;
    }

    /** بحث "تلميح": حقل بحث بأيقونة (قيمته بـ قيمة_الحقل). */
    public static EditText search(ViewGroup parent, Object hint) {
        EditText e = input(parent, hint);
        if (SahlIcons.PATHS.containsKey("search")) {
            IconDrawable d = new IconDrawable("search", TEXT_DIM);
            int s = dp(parent.getContext(), 20);
            d.setBounds(0, 0, s, s);
            e.setCompoundDrawablesRelative(d, null, null, null);
            e.setCompoundDrawablePadding(dp(parent.getContext(), 10));
        }
        return e;
    }

    /** بروفايل "الاسم" "وصف": ترويسة صورة شخصية (حرف أول) + اسم. */
    public static LinearLayout avatar(ViewGroup parent, Object name, Object subtitle) {
        Context c = parent.getContext();
        LinearLayout row = new LinearLayout(c);
        row.setOrientation(LinearLayout.HORIZONTAL);
        row.setGravity(Gravity.CENTER_VERTICAL);
        a11y(row, subtitle == null ? name
                : SahlRT.text(name) + "، " + SahlRT.text(subtitle));
        parent.addView(row, lp(parent, 14));
        TextView circle = new TextView(c);
        String n = SahlRT.text(name);
        circle.setText(n.isEmpty() ? "س" : n.substring(0, 1));
        circle.setTextSize(17);
        circle.setTypeface(font(true));
        circle.setTextColor(ON_ACCENT);
        circle.setGravity(Gravity.CENTER);
        circle.setBackground(rounded(ACCENT, 999, c));
        int s = dp(c, 48);
        row.addView(circle, new LinearLayout.LayoutParams(s, s));
        LinearLayout texts = new LinearLayout(c);
        texts.setOrientation(LinearLayout.VERTICAL);
        LinearLayout.LayoutParams tp = new LinearLayout.LayoutParams(
                0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
        tp.setMarginStart(dp(c, 14));
        row.addView(texts, tp);
        TextView t = new TextView(c);
        t.setText(n); t.setTextSize(16);
        t.setTypeface(font(true)); t.setTextColor(TEXT);
        texts.addView(t);
        if (subtitle != null && !SahlRT.text(subtitle).isEmpty()) {
            TextView sub = new TextView(c);
            sub.setText(SahlRT.text(subtitle));
            sub.setTextSize(13); sub.setTextColor(TEXT_DIM);
            texts.addView(sub);
        }
        enter(row, parent.getChildCount());
        return row;
    }

    /** شريحة "نص" ايقونة "x" { ... }: chip صغيرة مستديرة. */
    public static Button chip(ViewGroup parent, Object label, Object icon, final Click click) {
        Context c = parent.getContext();
        Button b = new Button(c);
        b.setText(SahlRT.text(label));
        b.setTextSize(14);
        b.setTextColor(ACCENT);
        b.setAllCaps(false);
        a11y(b, label);
        b.setMinHeight(dp(c, 48));
        b.setPadding(dp(c, 16), dp(c, 8), dp(c, 16), dp(c, 8));
        GradientDrawable bg = rounded(ACCENT_SOFT, 999, c);
        bg.setStroke(dp(c, 1), OUTLINE);
        b.setBackground(new RippleDrawable(ColorStateList.valueOf(0x22FFFFFF), bg, null));
        if (icon != null && SahlIcons.PATHS.containsKey(SahlRT.text(icon))) {
            IconDrawable d = new IconDrawable(SahlRT.text(icon), ACCENT);
            int s = dp(c, 18);
            d.setBounds(0, 0, s, s);
            b.setCompoundDrawablesRelative(d, null, null, null);
            b.setCompoundDrawablePadding(dp(c, 8));
        }
        b.setOnClickListener(v -> {
            v.animate().scaleX(0.96f).scaleY(0.96f).setDuration(90)
                    .withEndAction(() -> v.animate().scaleX(1f).scaleY(1f)
                            .setDuration(140).start()).start();
            if (click != null) {
                try { click.run(); }
                catch (Throwable e) { SahlRT.print("خطأ: " + e.getMessage()); }
            }
        });
        boolean inRow = parent instanceof LinearLayout
                && ((LinearLayout) parent).getOrientation() == LinearLayout.HORIZONTAL;
        LinearLayout.LayoutParams p = inRow
                ? new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
                : new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT,
                        ViewGroup.LayoutParams.WRAP_CONTENT);
        p.topMargin = dp(c, 8);
        if (inRow) { p.setMarginStart(dp(c, 4)); p.setMarginEnd(dp(c, 4)); }
        parent.addView(b, p);
        enter(b, parent.getChildCount());
        return b;
    }

    /** فاصل: خط فاصل هادي. */
    public static View divider(ViewGroup parent) {
        View v = new View(parent.getContext());
        decorative(v);
        v.setBackgroundColor(OUTLINE);
        LinearLayout.LayoutParams p = lp(parent, 14);
        p.height = Math.max(1, dp(parent.getContext(), 1));
        parent.addView(v, p);
        return v;
    }

    /** شارة "نص": badge صغيرة بلون السمة الناعم. */
    public static TextView badge(ViewGroup parent, Object text) {
        Context c = parent.getContext();
        TextView t = new TextView(c);
        t.setText(SahlRT.text(text));
        t.setTextSize(12);
        t.setTypeface(font(true));
        t.setTextColor(ACCENT);
        t.setGravity(Gravity.CENTER);
        t.setPadding(dp(c, 12), dp(c, 5), dp(c, 12), dp(c, 5));
        t.setBackground(rounded(ACCENT_SOFT, 999, c));
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        p.topMargin = dp(c, 8);
        parent.addView(t, p);
        enter(t, parent.getChildCount());
        return t;
    }


    // ---------- حالة تفاعلية إعلانية (حالة / منطقة_تفاعلية) ----------
    /**
     * تفاعلي(قيمة) / عداد_حالة(0): حامل حالة. قيمة_الحالة بتقرأ (وبتسجل المنطقة
     * التفاعلية اللي بتتبني دلوقتي كمعتمدة عليها)، وعين_الحالة بتغير
     * وبتعيد بناء المناطق المعتمدة بس — زي Compose/React بس بأدوات
     * أندرويد الأصلية. التغيير لنفس القيمة مبيعملش إعادة بناء.
     */
    public static final class State {
        Object value;
        Object previous;
        boolean computed;
        final java.util.ArrayList<Runnable> derived =
                new java.util.ArrayList<>();
        final java.util.LinkedHashSet<ReactiveRegion> dependents =
                new java.util.LinkedHashSet<>();
        final java.util.LinkedHashMap<Long, Object> listeners =
                new java.util.LinkedHashMap<>();
        long nextListener = 1;
        State(Object initial) { value = initial; }
    }

    /** المنطقة اللي بتتبني حالياً (لاكتشاف الاعتماديات تلقائياً). */
    private static final java.util.ArrayDeque<ReactiveRegion> TRACKING =
            new java.util.ArrayDeque<>();
    private static final java.util.LinkedHashSet<ReactiveRegion> ALL_REGIONS =
            new java.util.LinkedHashSet<>();

    public static Object state(Object initial) { return new State(initial); }

    private static State asState(Object o, String fn) {
        if (o instanceof State) return (State) o;
        throw new IllegalArgumentException(
                fn + " محتاجة حالة من تفاعلي(...) — جالها: " + SahlRT.text(o));
    }

    /** قيمة_الحالة(ح): قراءة + تسجيل اعتماد المنطقة الحالية إن وجدت. */
    public static Object stateValue(Object o) {
        State st = asState(o, "قيمة_الحالة");
        ReactiveRegion region = TRACKING.peek();
        if (region != null) {
            st.dependents.add(region);
            region.dependencies.add(st);
        }
        return st.value;
    }

    /** عين_الحالة(ح, قيمة): تغيير + إعادة بناء المعتمدين + إشعار
     *  المشتركين. المشتقة للقراءة بس؛ جوه دفعة_حالة الإشعار بيتجمع. */
    public static Object setState(Object o, Object value) {
        State st = asState(o, "عين_الحالة");
        if (st.computed)
            throw new RuntimeException(
                    "الحالة المشتقة للقراءة بس — غير الحالة الأصلية "
                    + "اللي اتبنت منها بـ«عين_الحالة»");
        return setStateInternal(st, value);
    }

    static Object setStateInternal(State st, Object value) {
        if (java.util.Objects.equals(st.value, value)
                || (st.value instanceof Number && value instanceof Number
                    && SahlRT.num(st.value) == SahlRT.num(value))) {
            return value; // نفس القيمة: مفيش إعادة بناء على الفاضي
        }
        st.previous = st.value;
        st.value = value;
        if (SahlWave27.batching()) {
            SahlWave27.queueBatch(st);
            return value;
        }
        SahlWave27.notifyState(st);
        return value;
    }

    /** زود_الحالة(ح, مقدار): عدّاد — مقدار افتراضي 1 (بيتظبط في المترجم). */
    public static Object incState(Object o, Object amount) {
        State st = asState(o, "زود_الحالة");
        if (!(st.value instanceof Number)) {
            throw new RuntimeException("الدالة «زود_الحالة» قيمة الحالة "
                    + "لازم يكون رقم، جاله «" + SahlRT.text(st.value) + "»");
        }
        if (!(amount instanceof Number)) {
            throw new RuntimeException("الدالة «زود_الحالة» مقدار الزيادة "
                    + "لازم يكون رقم، جاله «" + SahlRT.text(amount) + "»");
        }
        double by = SahlRT.num(amount);
        double cur = SahlRT.num(st.value);
        double next = cur + by;
        Object boxed = next == Math.floor(next) ? (Object) (long) next : (Object) next;
        return setState(st, boxed);
    }

    /** عند_تغير_الحالة(ح, دالة(قيمة)): اشتراك، يرجع رقم الاشتراك للإلغاء. */
    public static Object onStateChange(Object o, Object fn) {
        State st = asState(o, "عند_تغير_الحالة");
        long id = st.nextListener++;
        st.listeners.put(id, fn);
        return id;
    }

    /** الغ_اشتراك_الحالة(ح, رقم): إلغاء اشتراك سابق. */
    public static Object offStateChange(Object o, Object id) {
        State st = asState(o, "الغ_اشتراك_الحالة");
        if (id instanceof Number) st.listeners.remove(((Number) id).longValue());
        return true;
    }

    /** منطقة تفاعلية: حاوية بتتبني من دالة، وبتتعاد لوحدها عند تغير حالة قريتها. */
    public static final class ReactiveRegion extends LinearLayout {
        final Object builder;
        final java.util.LinkedHashSet<State> dependencies =
                new java.util.LinkedHashSet<>();
        boolean rebuilding = false;
        boolean dirtyAgain = false;
        boolean scheduled = false;
        ReactiveRegion(Context c, Object builder) {
            super(c);
            this.builder = builder;
            setOrientation(VERTICAL);
        }
        void scheduleRebuild() {
            if (rebuilding) { dirtyAgain = true; return; }
            if (scheduled) return; // دمج التغييرات المتتالية في إعادة واحدة
            scheduled = true;
            post(() -> { scheduled = false; rebuild(); });
        }
        void rebuild() {
            int guard = 0;
            do {
                dirtyAgain = false;
                rebuilding = true;
                for (State dep : dependencies) dep.dependents.remove(this);
                dependencies.clear();
                removeAllViews();
                TRACKING.push(this);
                pushContainer(this);
                try { SahlRT.callFn(builder); }
                catch (Throwable e) {
                    SahlRT.print("خطأ في منطقة_تفاعلية: " + e.getMessage());
                } finally {
                    popContainer();
                    TRACKING.pop();
                    rebuilding = false;
                }
                // باني بيغير الحالة اللي بيقراها = حلقة؛ سقف صريح بدل تعليق
            } while (dirtyAgain && ++guard < 10);
            if (dirtyAgain) SahlRT.print(
                    "منطقة_تفاعلية: وقفنا إعادة البناء بعد 10 مرات (حلقة حالة؟)");
        }
    }

    /**
     * منطقة_تفاعلية(دالة() { ...واجهة... }): بناء إعلاني — اكتب الواجهة
     * من قيمة_الحالة، وأي عين_الحالة/زود_الحالة هيعيد بناء المنطقة دي بس.
     */
    public static Object reactiveRegion(ViewGroup parent, Object builder) {
        ReactiveRegion region = new ReactiveRegion(parent.getContext(), builder);
        parent.addView(region, lp(parent, 4));
        ALL_REGIONS.add(region);
        region.rebuild();
        return region;
    }

    /** إعادة_بناء(): إعادة بناء كل المناطق التفاعلية يدوياً. */
    public static Object rebuildAll() {
        for (ReactiveRegion region : new ArrayList<>(ALL_REGIONS))
            region.scheduleRebuild();
        return true;
    }

    /** حدث_منطقة(منطقة): إعادة بناء منطقة واحدة يدوياً. */
    public static Object rebuildRegion(Object region) {
        if (region instanceof ReactiveRegion)
            ((ReactiveRegion) region).scheduleRebuild();
        return region;
    }

    // ---------- قائمة معاد تدويرها (RecyclerView-like بـ ListView) ----------
    /**
     * قائمة_معاد_تدويرها(عناصر, دالة(عنصر, موضع) { ...صف... }, ارتفاع؟):
     * ListView حقيقية بمحول (adapter) بيعيد استخدام هيكل الصف
     * (convertView) بدل بناء آلاف الصفوف — الصفوف الظاهرة بس بتتبني.
     * بصراحة: هيكل الصف بيُعاد استخدامه ومحتواه بيتبني من جديد كل مرة
     * (مش ViewHolder بمكونات ثابتة)، فهي مناسبة لقوائم طويلة بمحتوى خفيف.
     * الارتفاع ثابت افتراضياً 420dp لأن الجذر ScrollView (قائمة جوه
     * تمرير مبتتمددش لوحدها) — مرر ارتفاع تالت لو محتاج.
     */
    public static final class RecyclingAdapter extends BaseAdapter {
        final Context context;
        final Object builder;
        java.util.List<Object> items = new ArrayList<>();
        RecyclingAdapter(Context c, Object builder) {
            context = c; this.builder = builder;
        }
        @Override public int getCount() { return items.size(); }
        @Override public Object getItem(int position) { return items.get(position); }
        @Override public long getItemId(int position) { return position; }
        @Override public View getView(int position, View convertView, ViewGroup parent) {
            LinearLayout row;
            if (convertView instanceof LinearLayout) {
                row = (LinearLayout) convertView;   // إعادة تدوير الهيكل
                row.removeAllViews();
            } else {
                row = new LinearLayout(context);
                row.setOrientation(LinearLayout.VERTICAL);
                row.setPadding(dp(context, 16), dp(context, 12),
                        dp(context, 16), dp(context, 12));
                GradientDrawable bg = rounded(SURFACE, 18, context);
                bg.setStroke(dp(context, 1), OUTLINE);
                row.setBackground(bg);
            }
            Object item = items.get(position);
            row.setContentDescription(SahlRT.text(item));
            pushContainer(row);
            try { SahlRT.callFn(builder, item, (long) position); }
            catch (Throwable e) {
                SahlRT.print("خطأ في صف قائمة_معاد_تدويرها: " + e.getMessage());
            } finally { popContainer(); }
            return row;
        }
    }

    @SuppressWarnings("unchecked")
    private static java.util.List<Object> asItems(Object items, String fn) {
        if (items == null) return new ArrayList<>();
        if (items instanceof java.util.List)
            return new ArrayList<>((java.util.List<Object>) items);
        throw new IllegalArgumentException(
                fn + " محتاجة قائمة عناصر — جالها: " + SahlRT.text(items));
    }

    public static Object recyclingList(ViewGroup parent, Object items,
                                       Object builder, Object heightDp) {
        Context c = parent.getContext();
        ListView list = new ListView(c);
        RecyclingAdapter adapter = new RecyclingAdapter(c, builder);
        adapter.items = asItems(items, "قائمة_معاد_تدويرها");
        list.setAdapter(adapter);
        list.setDivider(null);
        list.setDividerHeight(dp(c, 8));
        list.setClipToPadding(false);
        list.setContentDescription("قائمة فيها " + adapter.getCount() + " عنصر");
        int h = heightDp instanceof Number ? (int) SahlRT.num(heightDp) : 420;
        LinearLayout.LayoutParams p = lp(parent, 12);
        p.height = dp(c, Math.max(80, h));
        parent.addView(list, p);
        return list;
    }

    /** حدث_قائمة_معاد_تدويرها(قائمة, عناصر_جديدة): تحديث البيانات وإعادة العرض. */
    public static Object updateRecyclingList(Object view, Object items) {
        if (view instanceof ListView
                && ((ListView) view).getAdapter() instanceof RecyclingAdapter) {
            RecyclingAdapter adapter =
                    (RecyclingAdapter) ((ListView) view).getAdapter();
            adapter.items = asItems(items, "حدث_قائمة_معاد_تدويرها");
            adapter.notifyDataSetChanged();
            ((ListView) view).setContentDescription(
                    "قائمة فيها " + adapter.getCount() + " عنصر");
        }
        return view;
    }

    /** عند_ضغط_عنصر(قائمة, دالة(عنصر, موضع)): ضغطة صف كامل. */
    public static Object onRecyclingItemClick(Object view, Object fn) {
        if (view instanceof ListView) {
            ListView list = (ListView) view;
            list.setOnItemClickListener((parent, row, position, id) -> {
                Object item = list.getAdapter() == null ? null
                        : list.getAdapter().getItem(position);
                try { SahlRT.callFn(fn, item, (long) position); }
                catch (Throwable e) { SahlRT.print("خطأ: " + e.getMessage()); }
            });
        }
        return view;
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
