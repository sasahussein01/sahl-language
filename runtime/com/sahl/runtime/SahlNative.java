package com.sahl.runtime;

/** جسر الناتيف (JNI) مكتوب النوع: ناتيف("add", 2, 3) بتنادي دالة
 *  C في libsahlnative.so حسب توقيعات sahl.json. مولّد من المترجم.
 *  التحقق (نوع/مدى/حدود) بيحصل هنا قبل أي نداء ناتيف، ورد النداء
 *  بيتنادى متزامناً على نفس الخيط ومتسلسل بقفل. */
public final class SahlNative {
    private static final String LIBRARY = "sahlnative";
    private static final String[] SIGNATURES = {};
    private static final Object CALLBACK_LOCK = new Object();
    private static final boolean LOADED;
    private static final String LOAD_ERROR;
    static {
        boolean ok = false;
        String error = "";
        try { System.loadLibrary(LIBRARY); ok = true; }
        catch (Throwable e) {
            error = e.getClass().getSimpleName() + ": "
                    + String.valueOf(e.getMessage());
        }
        LOADED = ok;
        LOAD_ERROR = error;
    }
    private SahlNative() {}



    private static RuntimeException bad(String msg) {
        return new RuntimeException(msg);
    }

    private static double numArg(Object v, String fn, int i) {
        if (v instanceof Boolean || !(v instanceof Number))
            throw bad("الدالة الناتيف «" + fn + "» المعامل " + (i + 1)
                    + " لازم يكون عدد");
        double d = ((Number) v).doubleValue();
        if (Double.isNaN(d) || Double.isInfinite(d))
            throw bad("الدالة الناتيف «" + fn + "» المعامل " + (i + 1)
                    + " عدد غير منتهي (NaN/لانهاية) مرفوض");
        return d;
    }

    private static int intArg(Object v, String fn, int i) {
        double d = numArg(v, fn, i);
        if (d != Math.floor(d) || d < Integer.MIN_VALUE
                || d > Integer.MAX_VALUE)
            throw bad("الدالة الناتيف «" + fn + "» المعامل " + (i + 1)
                    + " لازم يكون صحيح في مدى int");
        return (int) d;
    }

    private static long longArg(Object v, String fn, int i) {
        if (v instanceof Boolean || !(v instanceof Number))
            throw bad("الدالة الناتيف «" + fn + "» المعامل " + (i + 1)
                    + " لازم يكون صحيح طويل");
        Number n = (Number) v;
        double d = n.doubleValue();
        if (Double.isNaN(d) || Double.isInfinite(d)
                || d != Math.floor(d))
            throw bad("الدالة الناتيف «" + fn + "» المعامل " + (i + 1)
                    + " لازم يكون صحيح طويل");
        return n.longValue();
    }

    private static boolean boolArg(Object v, String fn, int i) {
        if (!(v instanceof Boolean))
            throw bad("الدالة الناتيف «" + fn + "» المعامل " + (i + 1)
                    + " لازم يكون منطقي (صح/غلط)");
        return (Boolean) v;
    }

    private static String stringArg(Object v, String fn, int i) {
        if (!(v instanceof String))
            throw bad("الدالة الناتيف «" + fn + "» المعامل " + (i + 1)
                    + " لازم يكون نص");
        String s = (String) v;
        if (s.length() > 4194304)
            throw bad("الدالة الناتيف «" + fn + "» المعامل " + (i + 1)
                    + " نص أطول من 4 مليون حرف مرفوض");
        if (s.indexOf(0) >= 0)
            throw bad("الدالة الناتيف «" + fn + "» المعامل " + (i + 1)
                    + " فيه حرف صفري NUL مرفوض في نص C");
        return s;
    }

    private static double[] arrayArg(Object v, String fn, int i) {
        if (v instanceof double[]) return (double[]) v;
        if (!(v instanceof java.util.List))
            throw bad("الدالة الناتيف «" + fn + "» المعامل " + (i + 1)
                    + " لازم يكون قائمة أعداد (مصفوفة_عدد)");
        java.util.List<?> list = (java.util.List<?>) v;
        if (list.size() > 1000000)
            throw bad("الدالة الناتيف «" + fn + "» المعامل " + (i + 1)
                    + " مصفوفة أكبر من مليون عدد مرفوضة");
        double[] out = new double[list.size()];
        for (int k = 0; k < list.size(); k++)
            out[k] = numArg(list.get(k), fn, i);
        return out;
    }

    private static Object callbackArg(Object v, String fn, int i) {
        if (!(v instanceof SahlRT.SahlFn))
            throw bad("الدالة الناتيف «" + fn + "» المعامل " + (i + 1)
                    + " لازم يكون دالة سهل (رد_نداء: عدد -> عدد)");
        return v;
    }

    private static Object wrapDouble(double r) {
        if (r == Math.floor(r) && Math.abs(r) < 9e15) return (long) r;
        return r;
    }

    private static void arity(Object[] a, String fn, int want,
                              boolean legacy) {
        int got = a.length - 1;
        boolean ok = legacy ? (got == want || got == want - 1)
                            : got == want;
        if (!ok)
            throw bad("الدالة الناتيف «" + fn + "» بتاخد " + want
                    + " معامل، جالها " + got);
    }

    private static Object argAt(Object[] a, int i) {
        return i + 1 < a.length ? a[i + 1] : 0L;
    }

    /** مكتبة_ناتيف(): اسم المكتبة الناتيف المعلنة. */
    public static Object libraryName(Object... a) { return LIBRARY; }

    /** هل_ناتيف_محمل(): هل الـ.so اتحملت فعلاً؟ */
    public static Object loaded(Object... a) { return LOADED; }

    /** دوال_ناتيف(): التوقيعات المعلنة كنصوص. */
    public static Object functions(Object... a) {
        return new java.util.ArrayList<>(
                java.util.Arrays.asList(SIGNATURES));
    }

    /** معلومات_ناتيف(): مكتبة/محمل/دوال/معمارية/خطأ تحميل. */
    public static Object info(Object... a) {
        java.util.Map<String, Object> out =
                new java.util.LinkedHashMap<>();
        out.put("المكتبة", LIBRARY);
        out.put("محمل", LOADED);
        out.put("الدوال", functions());
        out.put("المعمارية",
                System.getProperty("os.arch", ""));
        if (!LOADED) out.put("خطأ_تحميل", LOAD_ERROR);
        return out;
    }

    /** ناتيف("الاسم"، معاملات...): نداء دالة C معلنة ومكتوبة النوع. */
    public static Object call(Object... a) {
        if (a.length < 1 || !(a[0] instanceof String))
            throw bad("الدالة «ناتيف» أول قيمة لازم تكون اسم الدالة "
                    + "نص، مثال: ناتيف(\"add\", 2, 3)");
        String name = (String) a[0];
        if (!LOADED)
            throw bad("المكتبة الناتيف «" + LIBRARY + "» مش محملة ("
                    + LOAD_ERROR + ") — اتأكد إن sahl.json فيه قسم "
                    + "native وإن الـAPK فيه lib/<abi>/lib" + LIBRARY
                    + ".so لمعمارية الهاتف");
        switch (name) {
            default: break;
        }
        throw bad("دالة ناتيف مش معلنة في sahl.json "
                + "(native.functions): «" + name + "» — المعلن: "
                + String.join("، ", SIGNATURES));
    }
}
