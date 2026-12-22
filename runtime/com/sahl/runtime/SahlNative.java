package com.sahl.runtime;

/** جسر الناتيف (JNI): ناتيف("add", 2, 3) بتنادي دالة C في
 *  libsahlnative.so. مولّد من المترجم حسب sahl.json (native.library). */
public final class SahlNative {
    private static final String LIBRARY = "sahlnative";
    private static final boolean LOADED;
    static {
        boolean ok = false;
        try { System.loadLibrary(LIBRARY); ok = true; }
        catch (Throwable ignored) { }
        LOADED = ok;
    }
    private SahlNative() {}

    private static native double nativeCall(String name, double a, double b);

    /** مكتبة_ناتيف(): اسم المكتبة الناتيف المعلنة. */
    public static Object libraryName(Object... a) { return LIBRARY; }

    /** ناتيف("add", أ، ب؟): نداء دالة C. */
    public static Object call(Object... a) {
        if (a.length < 2 || a.length > 3)
            throw new RuntimeException(
                "الدالة «ناتيف» بتاخد من 2 لـ 3 قيمة، جالها " + a.length);
        if (!(a[0] instanceof String))
            throw new RuntimeException(
                "الدالة «ناتيف» أول قيمة لازم تكون اسم الدالة نص، "
                + "مثال: ناتيف(\"add\", 2, 3)");
        if (!LOADED)
            throw new RuntimeException(
                "المكتبة الناتيف «" + LIBRARY + "» مش محملة — اتأكد إن "
                + "sahl.json فيه قسم native وإن الـAPK فيه "
                + "lib/<abi>/lib" + LIBRARY + ".so لمعمارية الهاتف");
        double x = SahlRT.num(a[1]);
        double y = a.length > 2 ? SahlRT.num(a[2]) : 0;
        double r = nativeCall((String) a[0], x, y);
        if (r == Math.floor(r) && Math.abs(r) < 9e15) return (long) r;
        return r;
    }
}
