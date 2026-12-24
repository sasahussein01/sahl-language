package com.sahl.runtime;

import android.app.Activity;
import android.content.Context;
import android.content.pm.PackageManager;
import android.content.res.Configuration;
import android.graphics.Rect;
import android.os.Build;
import android.provider.Settings;
import android.util.DisplayMetrics;
import android.view.View;
import android.view.accessibility.AccessibilityManager;
import android.view.accessibility.AccessibilityNodeInfo;

import java.util.ArrayList;
import java.util.Calendar;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.TimeZone;

/**
 * موجة 26 — إمكانية وصول وتدويل وتخطيطات متكيفة.
 * الدوال النقية بنفس دلالات sahl_lang/wave26_adaptive.py حرفياً
 * (تباين WCAG، تنسيق محلي حتمي ar/en، فئات حجم Material 3).
 * دوال الجهاز بواجهات أندرويد الرسمية: AccessibilityManager،
 * announceForAccessibility، live region، تركيز وصول،
 * Configuration (أصغر عرض/نوع واجهة/خط)، leanback للتلفاز.
 * حد صريح: مفصلة القابل للطي محتاجة androidx.window مش موجودة —
 * layoutInfo بترجع foldable_known=false وhinge="unknown" بدل
 * تخمين، والتكيف بعرض النافذة الحالي بيغطي الطي/الفرد.
 */
public final class SahlWave26 {
    private SahlWave26() {}

    private static RuntimeException err(String msg) {
        return new RuntimeException(msg);
    }

    private static Map<String, Object> map(Object... p) {
        Map<String, Object> m = new LinkedHashMap<>();
        for (int i = 0; i + 1 < p.length; i += 2)
            m.put(String.valueOf(p[i]), p[i + 1]);
        return m;
    }

    private static Activity act() { return SahlRT.activity; }

    private static double num(Object v, String name) {
        if (!(v instanceof Number) || v instanceof Boolean)
            throw err("«" + name + "» مستنية رقم، جالها «"
                    + SahlRT.text(v) + "»");
        double d = ((Number) v).doubleValue();
        if (Double.isNaN(d) || Double.isInfinite(d))
            throw err("«" + name + "» الرقم لازم يكون منتهي");
        return d;
    }

    private static Object intLike(double d) {
        return d == Math.floor(d) && Math.abs(d) < 1e15
                ? (Object) (long) d : (Object) d;
    }

    private static View needView(Object v, String name) {
        if (!(v instanceof View))
            throw err("«" + name + "» مستنية عنصر واجهة أول قيمة");
        return (View) v;
    }

    // ---------- تباين WCAG / لمس / خط ----------

    private static double[] rgb(Object v) {
        String raw = SahlRT.text(v).trim();
        String h = raw.startsWith("#") ? raw.substring(1) : "";
        if (h.length() == 3)
            h = "" + h.charAt(0) + h.charAt(0) + h.charAt(1)
                    + h.charAt(1) + h.charAt(2) + h.charAt(2);
        if (h.length() != 6)
            throw err("لون غلط «" + raw
                    + "» — المتاح #RGB أو #RRGGBB زي #256B57");
        try {
            return new double[]{
                    Integer.parseInt(h.substring(0, 2), 16) / 255.0,
                    Integer.parseInt(h.substring(2, 4), 16) / 255.0,
                    Integer.parseInt(h.substring(4, 6), 16) / 255.0};
        } catch (NumberFormatException e) {
            throw err("لون غلط «" + raw
                    + "» — المتاح #RGB أو #RRGGBB زي #256B57");
        }
    }

    private static double luminance(double[] rgb) {
        double[] w = {0.2126, 0.7152, 0.0722};
        double sum = 0;
        for (int i = 0; i < 3; i++) {
            double c = rgb[i];
            sum += w[i] * (c <= 0.03928 ? c / 12.92
                    : Math.pow((c + 0.055) / 1.055, 2.4));
        }
        return sum;
    }

    public static Object contrastRatio(Object... a) {
        double l1 = luminance(rgb(a[0]));
        double l2 = luminance(rgb(a[1]));
        double ratio = (Math.max(l1, l2) + 0.05)
                / (Math.min(l1, l2) + 0.05);
        return Math.round(ratio * 100.0) / 100.0;
    }

    public static Object contrastOk(Object... a) {
        boolean large = a.length > 2 && Boolean.TRUE.equals(a[2]);
        double ratio = (Double) contrastRatio(a[0], a[1]);
        return ratio >= (large ? 3.0 : 4.5);
    }

    public static Object touchTargetOk(Object... a) {
        double w = num(a[0], "هدف_لمس_كافي");
        if (w < 0) throw err("«هدف_لمس_كافي» الحجم مينفعش يكون سالب");
        if (a.length < 2) return w >= 48;
        double h = num(a[1], "هدف_لمس_كافي");
        if (h < 0) throw err("«هدف_لمس_كافي» الحجم مينفعش يكون سالب");
        return w >= 48 && h >= 48;
    }

    public static Object adaptiveFontSize(Object... a) {
        double base = num(a[0], "حجم_خط_مكيف");
        double scale = a.length > 1 ? num(a[1], "حجم_خط_مكيف")
                : (act() == null ? 1.0
                   : act().getResources().getConfiguration().fontScale);
        double cap = a.length > 2 ? num(a[2], "حجم_خط_مكيف") : 1.3;
        if (base <= 0 || scale <= 0 || cap <= 0)
            throw err("«حجم_خط_مكيف» القيم لازم تكون موجبة");
        return intLike(Math.round(base * Math.min(scale, cap) * 100.0)
                / 100.0);
    }

    // ---------- وصول الجهاز ----------

    /** اعلن_وصول(نص) أو اعلن_وصول(عنصر, نص): إعلان لقارئ الشاشة. */
    public static Object announce(Object... a) {
        String text = SahlRT.text(a[a.length - 1]);
        if (text.trim().isEmpty())
            throw err("«اعلن_وصول» النص فاضي — مفيش حاجة تتقال لقارئ"
                    + " الشاشة");
        View target = null;
        if (a.length == 2) target = needView(a[0], "اعلن_وصول");
        else if (act() != null && act().getWindow() != null)
            target = act().getWindow().getDecorView();
        if (target == null) return false;
        target.announceForAccessibility(text);
        return true;
    }

    public static Object liveRegion(Object... a) {
        View v = needView(a[0], "منطقة_حية");
        String kind = SahlRT.text(a[1]).trim().toLowerCase(Locale.ROOT);
        int mode;
        String norm;
        if (kind.equals("مهذب") || kind.equals("polite")) {
            mode = View.ACCESSIBILITY_LIVE_REGION_POLITE;
            norm = "polite";
        } else if (kind.equals("عاجل") || kind.equals("assertive")) {
            mode = View.ACCESSIBILITY_LIVE_REGION_ASSERTIVE;
            norm = "assertive";
        } else if (kind.equals("بدون") || kind.equals("none")
                || kind.equals("مقفل")) {
            mode = View.ACCESSIBILITY_LIVE_REGION_NONE;
            norm = "none";
        } else {
            throw err("«منطقة_حية» النوع: مهذب أو عاجل أو بدون");
        }
        v.setAccessibilityLiveRegion(mode);
        if (!norm.equals("none"))
            v.setImportantForAccessibility(
                    View.IMPORTANT_FOR_ACCESSIBILITY_YES);
        return norm;
    }

    public static Object a11yFocus(Object... a) {
        View v = needView(a[0], "تركيز_وصول");
        v.setImportantForAccessibility(
                View.IMPORTANT_FOR_ACCESSIBILITY_YES);
        return v.performAccessibilityAction(
                AccessibilityNodeInfo.ACTION_ACCESSIBILITY_FOCUS, null);
    }

    public static Object hideFromReader(Object... a) {
        View v = needView(a[0], "اخفي_عن_قارئ");
        boolean hide = a.length < 2 || Boolean.TRUE.equals(a[1]);
        v.setImportantForAccessibility(hide
                ? View.IMPORTANT_FOR_ACCESSIBILITY_NO_HIDE_DESCENDANTS
                : View.IMPORTANT_FOR_ACCESSIBILITY_AUTO);
        return hide;
    }

    /** وصف_حالة: setStateDescription (أندرويد 11+)، وقبلها بيرجع
     *  غلط بصراحة بدل ما يبوظ وصف المحتوى. */
    public static Object stateDescription(Object... a) {
        View v = needView(a[0], "وصف_حالة");
        if (Build.VERSION.SDK_INT < 30) return false;
        v.setStateDescription(SahlRT.text(a[1]));
        return true;
    }

    private static AccessibilityManager a11yManager() {
        if (act() == null) return null;
        return (AccessibilityManager) act().getSystemService(
                Context.ACCESSIBILITY_SERVICE);
    }

    public static Object reducedMotion(Object... a) {
        if (act() == null) return false;
        try {
            float scale = Settings.Global.getFloat(
                    act().getContentResolver(),
                    Settings.Global.ANIMATOR_DURATION_SCALE, 1f);
            return scale == 0f;
        } catch (Exception e) {
            return false;
        }
    }

    public static Object a11ySettings(Object... a) {
        AccessibilityManager am = a11yManager();
        boolean reader = am != null && am.isEnabled();
        boolean touch = am != null && am.isTouchExplorationEnabled();
        float font = act() == null ? 1f
                : act().getResources().getConfiguration().fontScale;
        boolean contrast = false;
        if (act() != null) {
            try {
                contrast = Settings.Secure.getInt(
                        act().getContentResolver(),
                        "high_text_contrast_enabled", 0) == 1;
            } catch (Exception ignored) {}
        }
        boolean reduced = Boolean.TRUE.equals(reducedMotion());
        return map("مصدر", "جهاز", "source", "device",
                "قارئ_شاشة", reader, "screen_reader", reader,
                "استكشاف_لمس", touch, "touch_exploration", touch,
                "حجم_خط_نظام", (double) font, "font_scale", (double) font,
                "حركة_مخففة", reduced, "reduced_motion", reduced,
                "تباين_عالي", contrast, "high_contrast", contrast);
    }

    // ---------- تدويل نقي (نفس المفسر) ----------

    private static String[] localeParts(Object v) {
        String raw = SahlRT.text(v).trim().replace('_', '-');
        String low = raw.toLowerCase(Locale.ROOT);
        String numbering = "";
        int u = low.indexOf("-u-nu-");
        if (u >= 0) {
            numbering = low.substring(u + 6);
            low = low.substring(0, u);
            if (!numbering.equals("latn") && !numbering.equals("arab"))
                throw err("كود لغة غلط «" + raw + "» — مثال: ar أو "
                        + "ar-EG أو en أو ar-EG-u-nu-latn");
        }
        // BCP47 مختصر: لغة (-سكربت 4)? (-منطقة حرفين/3 أرقام)?
        String[] parts = low.split("-");
        int idx = 1;
        String script = null, region = null;
        if (idx < parts.length && parts[idx].matches("[a-z]{4}"))
            script = parts[idx++];
        if (idx < parts.length
                && parts[idx].matches("([a-z]{2}|[0-9]{3})"))
            region = parts[idx++];
        if (!parts[0].matches("[a-z]{2,3}") || idx != parts.length)
            throw err("كود لغة غلط «" + raw + "» — مثال: ar أو ar-EG"
                    + " أو en أو ar-EG-u-nu-latn");
        String norm = parts[0];
        if (script != null) norm += "-" + Character.toUpperCase(
                script.charAt(0)) + script.substring(1);
        if (region != null)
            norm += "-" + region.toUpperCase(Locale.ROOT);
        if (!numbering.isEmpty()) norm += "-u-nu-" + numbering;
        return new String[]{parts[0], numbering, norm};
    }

    private static boolean rtlLang(String lang) {
        return lang.equals("ar") || lang.equals("fa")
                || lang.equals("ur") || lang.equals("he")
                || lang.equals("iw") || lang.equals("ps")
                || lang.equals("sd") || lang.equals("yi")
                || lang.equals("dv") || lang.equals("ckb")
                || lang.equals("ug") || lang.equals("azb")
                || lang.equals("mzn") || lang.equals("nqo");
    }

    private static String currentLocale() {
        return SahlI18n.currentCode();
    }

    public static Object localeDirection(Object... a) {
        String code = a.length > 0 ? SahlRT.text(a[0])
                : currentLocale();
        return rtlLang(localeParts(code)[0]) ? "rtl" : "ltr";
    }

    public static Object isRtlLocale(Object... a) {
        return "rtl".equals(localeDirection(a));
    }

    // zh-Hant-TW -> zh-Hant -> zh (تقصير تدريجي، موجة 28)
    private static void addLocaleChain(List<Object> chain, String full) {
        String cand = full;
        while (!cand.isEmpty()) {
            if (!chain.contains(cand)) chain.add(cand);
            int u = cand.indexOf("-u-nu-");
            if (u >= 0) cand = cand.substring(0, u);
            else {
                int dash = cand.lastIndexOf('-');
                if (dash < 0) break;
                cand = cand.substring(0, dash);
            }
        }
    }

    public static Object localeFallbackChain(Object... a) {
        String norm = localeParts(a[0])[2];
        String def = a.length > 1 ? SahlRT.text(a[1])
                : SahlI18nConfig.DEFAULT_LOCALE;
        List<Object> chain = new ArrayList<>();
        addLocaleChain(chain, norm);
        if (!def.trim().isEmpty())
            addLocaleChain(chain, localeParts(def)[2]);
        return chain;
    }

    public static Object bidiIsolate(Object... a) {
        String kind = a.length > 1
                ? SahlRT.text(a[1]).trim().toLowerCase(Locale.ROOT)
                : "auto";
        String opener;
        if (kind.equals("تلقائي") || kind.equals("auto"))
            opener = "⁨";
        else if (kind.equals("يمين") || kind.equals("rtl")
                || kind.equals("من_اليمين")) opener = "⁧";
        else if (kind.equals("شمال") || kind.equals("ltr")
                || kind.equals("من_الشمال")) opener = "⁦";
        else throw err("«عزل_ثنائي» الاتجاه: تلقائي أو يمين أو شمال");
        return opener + SahlRT.text(a[0]) + "⁩";
    }

    private static boolean[] localeStyle(String code) {
        String[] p = localeParts(code);
        boolean arabic = p[0].equals("ar");
        boolean digits = arabic;
        if (p[1].equals("latn")) digits = false;
        if (p[1].equals("arab")) digits = true;
        return new boolean[]{arabic, digits};
    }

    private static String digits(String text, boolean arabicDigits) {
        if (!arabicDigits) return text;
        StringBuilder sb = new StringBuilder();
        for (char c : text.toCharArray())
            sb.append(c >= '0' && c <= '9'
                    ? (char) ('٠' + (c - '0')) : c);
        return sb.toString();
    }

    private static String formatNumber(double n, String code,
                                       Integer decimals) {
        boolean[] style = localeStyle(code);
        int dec = decimals != null ? decimals
                : (n == Math.floor(n) ? 0 : 2);
        String raw = String.format(Locale.US, "%,." + dec + "f",
                Math.abs(n));
        if (decimals == null && dec > 0) {
            while (raw.endsWith("0"))
                raw = raw.substring(0, raw.length() - 1);
            if (raw.endsWith("."))
                raw = raw.substring(0, raw.length() - 1);
        }
        if (style[0]) raw = raw.replace(",", "٬").replace(".", "٫");
        // -0.004 بمنزلتين صفر متقرب: من غير إشارة سالبة (موجة 28)
        if (n < 0 && raw.matches(".*[1-9].*")) raw = "-" + raw;
        return digits(raw, style[1]);
    }

    public static Object formatNumberLocale(Object... a) {
        double n = num(a[0], "تنسيق_عدد_محلي");
        String code = a.length > 1 ? SahlRT.text(a[1])
                : currentLocale();
        Integer dec = null;
        if (a.length > 2) {
            double d = num(a[2], "تنسيق_عدد_محلي");
            if (d != Math.floor(d) || d < 0 || d > 6)
                throw err("«تنسيق_عدد_محلي» المنازل العشرية 0..6");
            dec = (int) d;
        }
        return formatNumber(n, code, dec);
    }

    public static Object formatPercentLocale(Object... a) {
        double n = num(a[0], "تنسيق_نسبة_محلية");
        String code = a.length > 1 ? SahlRT.text(a[1])
                : currentLocale();
        return formatNumber(n * 100, code, null)
                + (localeStyle(code)[0] ? "٪" : "%");
    }

    public static Object formatCurrency(Object... a) {
        double amount = num(a[0], "تنسيق_عملة");
        String cur = SahlRT.text(a[1]).trim().toUpperCase(Locale.ROOT);
        if (!cur.matches("[A-Z]{3}"))
            throw err("كود عملة غلط «" + SahlRT.text(a[1])
                    + "» — 3 حروف زي EGP أو USD");
        String code = a.length > 2 ? SahlRT.text(a[2])
                : currentLocale();
        boolean arabic = localeStyle(code)[0];
        String symbol;
        switch (cur) {
            case "EGP": symbol = arabic ? "ج.م." : "EGP"; break;
            case "USD": symbol = "$"; break;
            case "EUR": symbol = "€"; break;
            case "SAR": symbol = arabic ? "ر.س." : "SAR"; break;
            case "AED": symbol = arabic ? "د.إ." : "AED"; break;
            case "KWD": symbol = arabic ? "د.ك." : "KWD"; break;
            case "GBP": symbol = "£"; break;
            default: symbol = cur;
        }
        String number = formatNumber(amount, code, 2);
        if (arabic) return number + " " + symbol;
        // السالب قبل الرمز: -$12.50 مش $-12.50 (موجة 28)
        return number.startsWith("-")
                ? "-" + symbol + number.substring(1)
                : symbol + number;
    }

    private static final String[] MONTHS_AR = {"يناير", "فبراير",
            "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس",
            "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"};
    private static final String[] MONTHS_EN = {"January", "February",
            "March", "April", "May", "June", "July", "August",
            "September", "October", "November", "December"};
    private static final String[] WEEKDAYS_AR = {"الاثنين",
            "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت",
            "الأحد"};
    private static final String[] WEEKDAYS_EN = {"Monday", "Tuesday",
            "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"};

    public static Object formatDateLocale(Object... a) {
        Calendar cal = Calendar.getInstance(
                TimeZone.getTimeZone("UTC"), Locale.ROOT);
        cal.setLenient(false);
        if (a[0] instanceof String) {
            String raw = ((String) a[0]).trim();
            String[] p = raw.split("-");
            if (p.length != 3 || p[0].length() != 4
                    || p[1].length() != 2 || p[2].length() != 2)
                throw err("«تنسيق_تاريخ_محلي» النص لازم YYYY-MM-DD،"
                        + " أو طابع زمني بالثواني (UTC)");
            try {
                cal.set(Integer.parseInt(p[0]),
                        Integer.parseInt(p[1]) - 1,
                        Integer.parseInt(p[2]), 0, 0, 0);
                cal.getTimeInMillis();
            } catch (Exception e) {
                throw err("تاريخ مش حقيقي «" + raw + "»");
            }
        } else {
            double ts = num(a[0], "تنسيق_تاريخ_محلي");
            cal.setTimeInMillis((long) (ts * 1000));
        }
        String code = a.length > 1 ? SahlRT.text(a[1])
                : currentLocale();
        String style = a.length > 2
                ? SahlRT.text(a[2]).trim().toLowerCase(Locale.ROOT)
                : "طويل";
        boolean[] st = localeStyle(code);
        int day = cal.get(Calendar.DAY_OF_MONTH);
        int month = cal.get(Calendar.MONTH);
        int year = cal.get(Calendar.YEAR);
        if (style.equals("قصير") || style.equals("short"))
            return digits(String.format(Locale.US, "%02d/%02d/%d",
                    day, month + 1, year), st[1]);
        if (!style.equals("طويل") && !style.equals("long")
                && !style.equals("متوسط") && !style.equals("medium"))
            throw err("«تنسيق_تاريخ_محلي» الأسلوب: طويل أو قصير");
        // Calendar: الأحد=1 .. السبت=7 -> فهرس الاثنين=0
        int wd = (cal.get(Calendar.DAY_OF_WEEK) + 5) % 7;
        String raw = st[0]
                ? WEEKDAYS_AR[wd] + " " + day + " " + MONTHS_AR[month]
                        + " " + year
                : WEEKDAYS_EN[wd] + ", " + MONTHS_EN[month] + " "
                        + day + ", " + year;
        return digits(raw, st[1]);
    }

    public static Object formatListLocale(Object... a) {
        if (!(a[0] instanceof List))
            throw err("«قائمة_محلية» مستنية قائمة");
        List<?> items = (List<?>) a[0];
        String code = a.length > 1 ? SahlRT.text(a[1])
                : currentLocale();
        boolean arabic = localeStyle(code)[0];
        List<String> parts = new ArrayList<>();
        for (Object x : items) parts.add(SahlRT.text(x));
        if (parts.isEmpty()) return "";
        if (parts.size() == 1) return parts.get(0);
        String head = String.join(arabic ? "، " : ", ",
                parts.subList(0, parts.size() - 1));
        if (arabic) return head + " و " + parts.get(parts.size() - 1);
        if (parts.size() == 2)
            return parts.get(0) + " and " + parts.get(1);
        return head + ", and " + parts.get(parts.size() - 1);
    }

    // ---------- تخطيط متكيف ----------

    private static double windowWidthDp() {
        if (act() == null) return 0;
        DisplayMetrics m = act().getResources().getDisplayMetrics();
        if (Build.VERSION.SDK_INT >= 30) {
            Rect b = act().getWindowManager()
                    .getCurrentWindowMetrics().getBounds();
            return b.width() / m.density;
        }
        Configuration c = act().getResources().getConfiguration();
        return c.screenWidthDp > 0 ? c.screenWidthDp
                : m.widthPixels / m.density;
    }

    private static String sizeClass(double w) {
        if (w <= 0)
            throw err("«فئة_حجم_شاشة» العرض لازم يكون موجب (dp)");
        if (w < 600) return "compact";
        if (w < 840) return "medium";
        if (w < 1200) return "expanded";
        if (w < 1600) return "large";
        return "xlarge";
    }

    public static Object windowSizeClass(Object... a) {
        double w = a.length > 0 ? num(a[0], "فئة_حجم_شاشة")
                : windowWidthDp();
        return sizeClass(w);
    }

    public static Object gridColumns(Object... a) {
        double w = num(a[0], "أعمدة_شبكة");
        double card = a.length > 1 ? num(a[1], "أعمدة_شبكة") : 160;
        double gap = a.length > 2 ? num(a[2], "أعمدة_شبكة") : 16;
        if (w <= 0 || card <= 0 || gap < 0)
            throw err("«أعمدة_شبكة» العرض والبطاقة موجبين والفجوة"
                    + " مش سالبة");
        return (long) Math.max(1, (int) ((w + gap) / (card + gap)));
    }

    public static Object adaptiveLayout(Object... a) {
        double w = a.length > 0 ? num(a[0], "تخطيط_متكيف")
                : windowWidthDp();
        String cls = sizeClass(w);
        String nav, navEn;
        long pad, maxW;
        boolean two;
        switch (cls) {
            case "compact":
                nav = "شريط_سفلي"; navEn = "bottom_bar";
                pad = 16; maxW = 600; two = false; break;
            case "medium":
                nav = "سكة_جانبية"; navEn = "rail";
                pad = 24; maxW = 840; two = false; break;
            case "expanded":
                nav = "سكة_جانبية"; navEn = "rail";
                pad = 24; maxW = 1040; two = true; break;
            case "large":
                nav = "درج_جانبي"; navEn = "drawer";
                pad = 32; maxW = 1200; two = true; break;
            default:
                nav = "درج_جانبي"; navEn = "drawer";
                pad = 32; maxW = 1440; two = true;
        }
        long cols = (Long) gridColumns(w, 160.0, 16.0);
        return map("فئة", cls, "class", cls,
                "عرض", intLike(w), "width_dp", intLike(w),
                "أعمدة", cols, "columns", cols,
                "تنقل", nav, "navigation", navEn,
                "حشوة", pad, "padding_dp", pad,
                "عرض_محتوى_أقصى", maxW, "max_content_dp", maxW,
                "لوحتين", two, "two_pane", two);
    }

    public static Object isTablet(Object... a) {
        double w;
        if (a.length > 0) {
            w = num(a[0], "هل_تابلت");
        } else if (act() != null) {
            w = act().getResources().getConfiguration()
                    .smallestScreenWidthDp;
        } else {
            return false;
        }
        if (w <= 0)
            throw err("«هل_تابلت» العرض لازم يكون موجب (dp)");
        return w >= 600;
    }

    public static Object isTv(Object... a) {
        if (act() == null) return false;
        int type = act().getResources().getConfiguration().uiMode
                & Configuration.UI_MODE_TYPE_MASK;
        return type == Configuration.UI_MODE_TYPE_TELEVISION
                || act().getPackageManager().hasSystemFeature(
                        PackageManager.FEATURE_LEANBACK);
    }

    public static Object layoutInfo(Object... a) {
        if (act() == null)
            return map("مصدر", "جهاز", "source", "device",
                    "فئة", "غير_معروف", "class", "unknown");
        Configuration c = act().getResources().getConfiguration();
        DisplayMetrics m = act().getResources().getDisplayMetrics();
        double widthDp = windowWidthDp();
        double heightDp = m.heightPixels / m.density;
        int type = c.uiMode & Configuration.UI_MODE_TYPE_MASK;
        String device, deviceEn;
        if (Boolean.TRUE.equals(isTv())) {
            device = "تلفاز"; deviceEn = "tv";
        } else if (type == Configuration.UI_MODE_TYPE_WATCH) {
            device = "ساعة"; deviceEn = "watch";
        } else if (type == Configuration.UI_MODE_TYPE_CAR) {
            device = "سيارة"; deviceEn = "car";
        } else if (c.smallestScreenWidthDp >= 600) {
            device = "تابلت"; deviceEn = "tablet";
        } else {
            device = "هاتف"; deviceEn = "phone";
        }
        boolean landscape = c.orientation
                == Configuration.ORIENTATION_LANDSCAPE;
        boolean dark = (c.uiMode & Configuration.UI_MODE_NIGHT_MASK)
                == Configuration.UI_MODE_NIGHT_YES;
        String locale = currentLocale();
        return map("مصدر", "جهاز", "source", "device",
                "فئة", sizeClass(widthDp), "class", sizeClass(widthDp),
                "عرض", intLike(Math.round(widthDp * 10) / 10.0),
                "width_dp", intLike(Math.round(widthDp * 10) / 10.0),
                "ارتفاع", intLike(Math.round(heightDp * 10) / 10.0),
                "height_dp", intLike(Math.round(heightDp * 10) / 10.0),
                "أصغر_عرض", (long) c.smallestScreenWidthDp,
                "smallest_width_dp", (long) c.smallestScreenWidthDp,
                "نوع_جهاز", device, "device_type", deviceEn,
                "أفقي", landscape, "landscape", landscape,
                "وضع_ليلي", dark, "dark_mode", dark,
                "كثافة", (double) m.density,
                "density", (double) m.density,
                "حجم_خط_نظام", (double) c.fontScale,
                "font_scale", (double) c.fontScale,
                "لغة", locale, "locale", locale,
                "اتجاه_لغة", localeDirection(locale),
                "قابل_طي_معروف", false, "foldable_known", false,
                "مفصلة", "غير_معروف", "hinge", "unknown");
    }

    private static Object layoutCallback;
    private static String lastLayoutKey = "";

    /** عند_تغير_تخطيط(دالة): بتتنادى بقاموس تخطيط_متكيف لما فئة
     *  الحجم أو الاتجاه يتغيروا (طي/فرد/تدوير/نافذتين). */
    public static Object onLayoutChange(Object... a) {
        if (act() == null || act().getWindow() == null) return false;
        layoutCallback = a[0];
        View decor = act().getWindow().getDecorView();
        lastLayoutKey = layoutKey();
        decor.addOnLayoutChangeListener(
                (v, l, t, r, b, ol, ot, orr, ob) -> {
                    String key = layoutKey();
                    if (!key.equals(lastLayoutKey)
                            && layoutCallback != null) {
                        lastLayoutKey = key;
                        try {
                            SahlRT.callFn(layoutCallback,
                                    adaptiveLayout());
                        } catch (Throwable ignored) {}
                    }
                });
        return true;
    }

    private static String layoutKey() {
        if (act() == null) return "";
        Configuration c = act().getResources().getConfiguration();
        return sizeClass(windowWidthDp()) + "|" + c.orientation;
    }

    // ---------- اتجاه منطقي / تلفاز ----------

    public static Object layoutDirection(Object... a) {
        if (a.length > 0) {
            View v = needView(a[0], "اتجاه_واجهة");
            int dir = v.getLayoutDirection();
            if (dir == View.LAYOUT_DIRECTION_RTL) return "rtl";
            if (dir == View.LAYOUT_DIRECTION_LTR) return "ltr";
            // INHERIT/LOCALE: بيتحل من لغة الواجهة الحالية
        }
        return localeDirection(currentLocale());
    }

    public static Object setLayoutDirection(Object... a) {
        View v = needView(a[0], "عين_اتجاه_واجهة");
        String kind = SahlRT.text(a[1]).trim()
                .toLowerCase(Locale.ROOT);
        int dir;
        String norm;
        if (kind.equals("يمين") || kind.equals("rtl")
                || kind.equals("من_اليمين")) {
            dir = View.LAYOUT_DIRECTION_RTL; norm = "rtl";
        } else if (kind.equals("شمال") || kind.equals("ltr")
                || kind.equals("من_الشمال")) {
            dir = View.LAYOUT_DIRECTION_LTR; norm = "ltr";
        } else if (kind.equals("تلقائي") || kind.equals("auto")) {
            dir = View.LAYOUT_DIRECTION_LOCALE; norm = "auto";
        } else if (kind.equals("وراثة") || kind.equals("inherit")) {
            dir = View.LAYOUT_DIRECTION_INHERIT; norm = "inherit";
        } else {
            throw err("«عين_اتجاه_واجهة» الاتجاه: يمين أو شمال أو"
                    + " تلقائي أو وراثة");
        }
        v.setLayoutDirection(dir);
        return norm;
    }

    /** حشوة_منطقية(عنصر, بداية, فوق, نهاية, تحت) بـdp: البداية
     *  يمين في RTL وشمال في LTR تلقائياً (setPaddingRelative). */
    public static Object logicalPadding(Object... a) {
        View v = needView(a[0], "حشوة_منطقية");
        double[] vals = new double[4];
        for (int i = 0; i < 4; i++) {
            vals[i] = num(a[i + 1], "حشوة_منطقية");
            if (vals[i] < 0)
                throw err("«حشوة_منطقية» القيم مينفعش تكون سالبة (dp)");
        }
        float density = v.getResources().getDisplayMetrics().density;
        v.setPaddingRelative(
                Math.round((float) vals[0] * density),
                Math.round((float) vals[1] * density),
                Math.round((float) vals[2] * density),
                Math.round((float) vals[3] * density));
        List<Object> out = new ArrayList<>();
        for (double x : vals) out.add(intLike(x));
        return out;
    }

    /** تركيز_ريموت(عنصر, اطلب؟): قابل للتركيز بالريموت/D-pad،
     *  وطلب تركيز فوري اختياري. */
    public static Object remoteFocus(Object... a) {
        View v = needView(a[0], "تركيز_ريموت");
        v.setFocusable(true);
        v.setFocusableInTouchMode(false);
        if (a.length > 1 && Boolean.TRUE.equals(a[1]))
            return v.requestFocus();
        return true;
    }

    /** حشوة_تلفاز(عنصر, نسبة؟): حشوة overscan آمنة على التلفاز
     *  بس؛ على غير التلفاز بترجع غلط من غير ما تغير حاجة. */
    public static Object tvOverscanPadding(Object... a) {
        View v = needView(a[0], "حشوة_تلفاز");
        double pct = a.length > 1 ? num(a[1], "حشوة_تلفاز") : 5;
        if (pct < 0 || pct > 15)
            throw err("«حشوة_تلفاز» النسبة 0..15٪ من كل ناحية");
        if (!Boolean.TRUE.equals(isTv())) return false;
        DisplayMetrics m = v.getResources().getDisplayMetrics();
        int px = (int) Math.round(m.widthPixels * pct / 100.0);
        int py = (int) Math.round(m.heightPixels * pct / 100.0);
        v.setPaddingRelative(px, py, px, py);
        return true;
    }
}
