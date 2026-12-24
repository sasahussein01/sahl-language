package com.sahl.runtime;

import android.app.Activity;
import android.content.Context;
import android.content.SharedPreferences;
import android.content.res.Configuration;
import android.content.res.Resources;
import android.os.Build;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * ترجمة سهل (i18n): ترجمات sahl.json (locales: ar/en/...) بتتولد
 * موارد أندرويد حقيقية res/values/strings.xml وvalues-ar/ و
 * values-en/، وترجمة("مفتاح") بتقرأ من الموارد دي بمفتاح مورد
 * sahl_<md5(key)> (نفس حساب المترجم)، مع جدول مدمج مولّد
 * (SahlI18nConfig) احتياطي لمفتاح ناقص. سلسلة الاحتياط:
 * اللغة الحالية -> الافتراضية -> المفتاح نفسه (مفيش نص مخترع).
 *
 * بدل_اللغة("en") بيحفظ الاختيار وبيعيد بناء النشاط باللغة
 * الجديدة واتجاهها (ar RTL وen LTR)، والاختيار بيتصان عبر
 * إعادة التشغيل وبيتطبق في onCreate قبل بناء الواجهة.
 * ترجمة("مرحباً", {"اسم": "مصطفى"}) بيستبدل {اسم} في النص،
 * وقائمة بتستبدل {0} و{1}.
 */
public final class SahlI18n {
    private SahlI18n() {}

    private static final String PREFS = "sahl_i18n";

    private static SharedPreferences prefs(Context c) {
        return c.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    }

    /** اللغة الحالية: المحفوظة أو الافتراضية من sahl.json. */
    public static String currentCode() {
        Activity act = SahlRT.activity;
        if (act != null) {
            String saved = prefs(act).getString("locale", null);
            if (saved != null && !saved.isEmpty()) return saved;
        }
        return SahlI18nConfig.DEFAULT_LOCALE;
    }

    /** اللغة المطبقة صراحة (محفوظة أو معلنة في sahl.json) أو null. */
    public static String appliedLocale() {
        Activity act = SahlRT.activity;
        if (act != null) {
            String saved = prefs(act).getString("locale", null);
            if (saved != null && !saved.isEmpty()) return saved;
        }
        return SahlI18nConfig.TABLE.length > 0
                || SahlI18nConfig.PLURAL_TABLE.length > 0
                ? SahlI18nConfig.DEFAULT_LOCALE : null;
    }

    public static boolean isRtl(String code) {
        if (code == null) return true;
        String lang = code.split("-")[0].toLowerCase(Locale.ROOT);
        return lang.equals("ar") || lang.equals("fa")
                || lang.equals("ur") || lang.equals("he")
                || lang.equals("ps") || lang.equals("sd");
    }

    private static Locale localeOf(String code) {
        String[] parts = code.split("-", 2);
        return parts.length > 1
                ? new Locale(parts[0], parts[1])
                : new Locale(parts[0]);
    }

    private static void apply(Activity act, String code) {
        Locale locale = localeOf(code);
        Locale.setDefault(locale);
        Resources res = act.getResources();
        Configuration cfg = new Configuration(res.getConfiguration());
        cfg.setLocale(locale);
        if (Build.VERSION.SDK_INT >= 17)
            cfg.setLayoutDirection(locale);
        // تحديث موارد النشاط نفسه: ترجمة() والموارد بيقروا باللغة دي
        res.updateConfiguration(cfg, res.getDisplayMetrics());
    }

    /** بيتنادى من MainActivity المولد أول onCreate قبل الواجهة. */
    public static void applySaved(Activity act) {
        SahlRT.activity = act;
        String saved = prefs(act).getString("locale", null);
        if (saved != null && !saved.isEmpty()) apply(act, saved);
        else if (SahlI18nConfig.TABLE.length > 0
                || SahlI18nConfig.PLURAL_TABLE.length > 0)
            apply(act, SahlI18nConfig.DEFAULT_LOCALE);
    }

    // ---------- واجهة سهل ----------

    /** اللغة_الحالية(): كود اللغة الحالية ("ar"/"en"). */
    public static Object locale(Object... a) {
        return currentCode();
    }

    /**
     * بدل_اللغة("en"): حفظ + إعادة بناء الواجهة باللغة واتجاهها.
     * لغة مش معلنة في locales بترجع غلط من غير ما تغير حاجة.
     */
    public static Object setLocale(Object... a) {
        if (a.length < 1) return false;
        String code = SahlRT.text(a[0]).trim();
        if (code.isEmpty()) return false;
        if ((SahlI18nConfig.TABLE.length > 0
                || SahlI18nConfig.PLURAL_TABLE.length > 0) && !known(code)) {
            SahlUI.toast("اللغة «" + code
                    + "» مش معلنة في locales في sahl.json");
            return false;
        }
        Activity act = SahlRT.activity;
        if (act == null) return false;
        boolean changed = !code.equals(currentCode());
        prefs(act).edit().putString("locale", code).apply();
        apply(act, code);
        if (changed) act.recreate();
        return code;
    }

    private static boolean known(String code) {
        // موجة 26: ar-EG معروفة لو ar معلنة (سلسلة احتياط اللغة)
        String parent = code.split("-")[0];
        for (String[] row : SahlI18nConfig.TABLE)
            if (row[0].equals(code) || row[0].equals(parent)) return true;
        for (String[] row : SahlI18nConfig.PLURAL_TABLE)
            if (row[0].equals(code) || row[0].equals(parent)) return true;
        return false;
    }

    /** سلسلة احتياط: الحالية، لغتها الأم، الافتراضية، لغتها الأم. */
    private static String[] fallbackChain() {
        java.util.List<String> chain = new java.util.ArrayList<>();
        for (String code : new String[]{currentCode(),
                SahlI18nConfig.DEFAULT_LOCALE}) {
            if (!chain.contains(code)) chain.add(code);
            String parent = code.split("-")[0];
            if (!chain.contains(parent)) chain.add(parent);
        }
        return chain.toArray(new String[0]);
    }

    /** ترجمة(مفتاح، قيم؟): نص المفتاح باللغة الحالية من الموارد. */
    public static Object tr(Object... a) {
        if (a.length < 1) return "";
        String key = SahlRT.text(a[0]);
        String text = fromResources(key);
        if (text == null)
            for (String code : fallbackChain()) {
                text = fromTable(code, key);
                if (text != null) break;
            }
        if (text == null) text = key;
        if (a.length > 1) text = substitute(text, a[1]);
        return text;
    }

    private static String fromResources(String key) {
        Activity act = SahlRT.activity;
        if (act == null || (SahlI18nConfig.TABLE.length == 0
                && SahlI18nConfig.PLURAL_TABLE.length == 0)) return null;
        try {
            Resources res = act.getResources();
            int id = res.getIdentifier(resourceName(key), "string",
                    act.getPackageName());
            if (id != 0) return res.getString(id);
        } catch (Exception ignored) {}
        return null;
    }

    private static String fromTable(String code, String key) {
        for (String[] row : SahlI18nConfig.TABLE)
            if (row[0].equals(code) && row[1].equals(key)) return row[2];
        return null;
    }

    /** نفس اسم المورد اللي المترجم بيولده في strings.xml. */
    static String resourceName(String key) {
        try {
            byte[] digest = MessageDigest.getInstance("MD5")
                    .digest(key.getBytes(StandardCharsets.UTF_8));
            StringBuilder sb = new StringBuilder("sahl_");
            for (int i = 0; i < 6; i++)
                sb.append(String.format(Locale.ROOT, "%02x", digest[i]));
            return sb.toString();
        } catch (Exception e) {
            return "sahl_" + Integer.toHexString(key.hashCode());
        }
    }

    // ---------- جمع i18n (موجة 1.1) ----------
    /** صيغة_جمع(عدد، لغة؟): CLDR — عربي كامل وإنجليزي one/other. */
    public static Object pluralCategory(Object countValue, Object... rest) {
        double count = countNumber(countValue, "صيغة_جمع");
        String locale = rest.length > 0 && rest[0] != null
                ? SahlRT.text(rest[0]) : currentCode();
        return category(locale, count);
    }

    static String category(String locale, double count) {
        String lang = locale == null ? "ar"
                : locale.split("-")[0].toLowerCase(Locale.ROOT);
        double n = Math.abs(count);
        boolean integer = n == Math.floor(n);
        if (lang.equals("ar")) {
            if (!integer) return "other";
            long i = (long) n;
            if (i == 0) return "zero";
            if (i == 1) return "one";
            if (i == 2) return "two";
            long mod = i % 100;
            if (mod >= 3 && mod <= 10) return "few";
            if (mod >= 11 && mod <= 99) return "many";
            return "other";
        }
        return integer && (long) n == 1 ? "one" : "other";
    }

    private static double countNumber(Object v, String name) {
        if (!(v instanceof Number) || v instanceof Boolean)
            throw new RuntimeException(
                    "«" + name + "» العدد لازم يكون رقم، جاله " + SahlRT.text(v));
        return ((Number) v).doubleValue();
    }

    /**
     * جمع(مفتاح، عدد، قيم؟): نص الجمع من موارد <plurals> الحقيقية
     * (getQuantityString) أو الجدول المدمج احتياطياً، بصيغة CLDR
     * للغة الحالية ثم الافتراضية ثم المفتاح نفسه. {عدد} بيتبدل.
     */
    public static Object plural(Object keyValue, Object countValue,
                                Object... rest) {
        String key = SahlRT.text(keyValue);
        double count = countNumber(countValue, "جمع");
        String text = null;
        // موارد أندرويد بتختار بالعدد الصحيح؛ الكسور من الجدول
        // عشان صيغة other العربية للكسور تفضل مطابقة للمفسر
        if (count == Math.floor(count)) text = pluralFromResources(key, count);
        if (text == null)
            for (String code : fallbackChain()) {
                text = pluralFromTable(code, key, count);
                if (text != null) break;
            }
        if (text == null) {
            // قيمة نصية عادية لنفس المفتاح تشتغل كقالب واحد
            for (String code : fallbackChain()) {
                text = fromTable(code, key);
                if (text != null) break;
            }
        }
        if (text == null) text = key;
        text = substituteCount(text, count);
        if (rest.length > 0) text = substitute(text, rest[0]);
        return text;
    }

    private static String pluralFromResources(String key, double count) {
        Activity act = SahlRT.activity;
        if (act == null || SahlI18nConfig.PLURAL_TABLE.length == 0) return null;
        try {
            Resources res = act.getResources();
            int id = res.getIdentifier(resourceName(key), "plurals",
                    act.getPackageName());
            if (id != 0) {
                String text = res.getQuantityString(id, (int) Math.round(count));
                return text == null ? null : text.replace("%%", "%");
            }
        } catch (Exception ignored) {}
        return null;
    }

    private static String pluralFromTable(String code, String key,
                                          double count) {
        String cat = category(code, count);
        String other = null;
        for (String[] row : SahlI18nConfig.PLURAL_TABLE) {
            if (!row[0].equals(code) || !row[1].equals(key)) continue;
            if (row[2].equals(cat)) return row[3];
            if (row[2].equals("other")) other = row[3];
        }
        return other;
    }

    /** جمع_نص(عدد، {one: ...، other: ...}، قيم؟): صيغ مضمنة في الكود. */
    public static Object pluralText(Object countValue, Object formsValue,
                                    Object... rest) {
        double count = countNumber(countValue, "جمع_نص");
        if (!(formsValue instanceof Map))
            throw new RuntimeException("«جمع_نص» بتاخد قاموس صيغ فيه other: "
                    + "جمع_نص(عدد، {\"one\": \"عنصر\"، \"other\": \"{عدد} عنصر\"})");
        Map<?, ?> forms = (Map<?, ?>) formsValue;
        String cat = category(currentCode(), count);
        String text = formOf(forms, cat);
        if (text == null) text = formOf(forms, "other");
        if (text == null)
            throw new RuntimeException(
                    "«جمع_نص»: صيغة other إجبارية (احتياطي أي عدد)");
        text = substituteCount(text, count);
        if (rest.length > 0) text = substitute(text, rest[0]);
        return text;
    }

    private static String formOf(Map<?, ?> forms, String cat) {
        String[] aliases;
        switch (cat) {
            case "zero": aliases = new String[]{"zero", "صفر", "لا_شيء"}; break;
            case "one": aliases = new String[]{"one", "واحد", "مفرد"}; break;
            case "two": aliases = new String[]{"two", "اثنان", "مثنى"}; break;
            case "few": aliases = new String[]{"few", "قليل", "قليلة"}; break;
            case "many": aliases = new String[]{"many", "كثير", "كثيرة"}; break;
            default: aliases = new String[]{"other", "أخرى", "اخرى", "عام"};
        }
        for (String alias : aliases) {
            Object v = forms.get(alias);
            if (v != null) return SahlRT.text(v);
        }
        return null;
    }

    private static String substituteCount(String text, double count) {
        String shown = count == Math.floor(count)
                ? String.valueOf((long) count)
                : String.valueOf(count);
        return text.replace("{عدد}", shown)
                .replace("{count}", shown).replace("{0}", shown);
    }

    private static String substitute(String text, Object args) {
        String out = text;
        if (args instanceof Map) {
            for (Map.Entry<?, ?> e : ((Map<?, ?>) args).entrySet())
                out = out.replace("{" + SahlRT.text(e.getKey()) + "}",
                        SahlRT.text(e.getValue()));
        } else if (args instanceof List) {
            List<?> list = (List<?>) args;
            for (int i = 0; i < list.size(); i++)
                out = out.replace("{" + i + "}",
                        SahlRT.text(list.get(i)));
        }
        return out;
    }
}
