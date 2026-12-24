package com.sahl.runtime;

import android.app.Activity;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.BatteryManager;
import android.os.Build;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.util.Log;
import android.widget.Toast;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Sahl runtime: dynamic values + deep Android APIs exposed to Sahl programs.
 * Everything here goes through normal Android APIs and the Android
 * permission system — a language cannot exceed OS limits.
 */
public final class SahlRT {
    public static Activity activity;
    private SahlRT() {}

    /** ارمي قيمة: القيمة بتتحفظ بنوعها زي المفسر (موجة 19) —
     *  ارمي 42 ثم خطأ + 1 = 43، مش نص. الرسالة نص القيمة. */
    public static final class SahlThrow extends RuntimeException {
        public final Object value;
        public SahlThrow(Object value) {
            super(text(value));
            this.value = value;
        }
    }

    // ---------- dynamic values ----------
    private static final ThreadLocal<java.util.Set<Object>> TEXT_SEEN =
            ThreadLocal.withInitial(
                    () -> java.util.Collections.newSetFromMap(
                            new java.util.IdentityHashMap<>()));

    public static String text(Object v) {
        if (v instanceof java.util.Collection || v instanceof Map) {
            java.util.Set<Object> seen = TEXT_SEEN.get();
            // سقف عمق (موجة CW): قائمة متداخلة 10000 كانت
            // StackOverflow بيوقع التطبيق، والمفسر بيرفض بعربي
            if (seen.size() >= 512) throw new RuntimeException(
                    "التداخل عميق قوي — قلل العمق");
            if (!seen.add(v)) return "...";
            try {
                return textInner(v);
            } finally {
                seen.remove(v);
                if (seen.isEmpty()) TEXT_SEEN.remove();
            }
        }
        return textInner(v);
    }

    private static String textInner(Object v) {
        if (v == null) return "فاضي";
        if (v instanceof AsyncGenerator) return v.toString();
        if (v instanceof Generator) return v.toString();
        if (v instanceof Boolean) return (Boolean) v ? "صح" : "غلط";
        if (v instanceof Double) {
            double d = (Double) v;
            // نفس صيغة المفسر (موجة 35): الصحيح الكبير كان بيتلجم
            // لـ Long.MAX_VALUE بصمت، وInfinity/NaN و1.0E-5
            // كانوا بيختلفوا عن inf/nan و1e-05 في المفسر
            if (Double.isNaN(d)) return "nan";
            if (Double.isInfinite(d)) return d > 0 ? "inf" : "-inf";
            if (d == Math.floor(d)) {
                if (Math.abs(d) < 9.0e15) return String.valueOf((long) d);
                return new java.math.BigDecimal(d).toPlainString();
            }
            String s = String.valueOf(d);
            int e = s.indexOf('E');
            if (e >= 0) {
                String mantissa = s.substring(0, e);
                if (mantissa.endsWith(".0")) {
                    mantissa = mantissa.substring(
                            0, mantissa.length() - 2);
                }
                int exp = Integer.parseInt(s.substring(e + 1));
                s = mantissa + "e" + (exp < 0 ? "-" : "+")
                        + String.format("%02d", Math.abs(exp));
            }
            return s;
        }
        if (v instanceof java.util.Set) {
            java.util.Set<?> set = (java.util.Set<?>) v;
            if (set.isEmpty()) return "طقم()";
            StringBuilder sb = new StringBuilder("{");
            boolean first = true;
            for (Object item : set) {
                if (!first) sb.append("، ");
                first = false;
                sb.append(text(item));
            }
            return sb.append("}").toString();
        }
        if (v instanceof List) {
            StringBuilder sb = new StringBuilder("[");
            List<?> l = (List<?>) v;
            for (int i = 0; i < l.size(); i++) {
                if (i > 0) sb.append("، ");
                sb.append(text(l.get(i)));
            }
            return sb.append("]").toString();
        }
        if (v instanceof Map
                && Boolean.TRUE.equals(((Map<?, ?>) v).get("__result"))) {
            Map<?, ?> r = (Map<?, ?>) v;
            return Boolean.TRUE.equals(r.get("ناجح"))
                    ? "نجاح(" + text(r.get("القيمة")) + ")"
                    : "فشل(" + text(r.get("الخطأ")) + ")";
        }
        if (v instanceof Map) {
            StringBuilder sb = new StringBuilder("{");
            boolean first = true;
            for (Map.Entry<?, ?> e : ((Map<?, ?>) v).entrySet()) {
                if (!first) sb.append("، ");
                first = false;
                sb.append(text(e.getKey())).append(": ").append(text(e.getValue()));
            }
            return sb.append("}").toString();
        }
        return String.valueOf(v);
    }

    public static double num(Object v) {
        if (v instanceof Number) return ((Number) v).doubleValue();
        if (v instanceof Boolean) return (Boolean) v ? 1 : 0;
        if (v instanceof String) {
            // نحو صارم واحد مع المفسر (موجة 35): أرقام عربية
            // ٠-٩ وفاصلة عشرية ٫ وفاصلة آلاف ٬، ورفض
            // Infinity/NaN/هيكس اللي parseDouble كان بيقبلها
            String s = ((String) v).trim();
            StringBuilder sb = new StringBuilder(s.length());
            for (int i = 0; i < s.length(); i++) {
                char c = s.charAt(i);
                if (c >= '٠' && c <= '٩') sb.append((char) ('0' + c - '٠'));
                else if (c == '٫') sb.append('.');
                else if (c == '٬') { /* فاصلة آلاف: تتخطى */ }
                else sb.append(c);
            }
            s = sb.toString();
            if (s.matches("[+-]?(\\d+(\\.\\d*)?|\\.\\d+)([eE][+-]?\\d+)?")) {
                return Double.parseDouble(s);
            }
        }
        throw new RuntimeException(
                "مش قادر أحول «" + text(v) + "» لرقم");
    }

    public static boolean truthy(Object v) {
        if (v == null) return false;
        if (v instanceof Boolean) return (Boolean) v;
        if (v instanceof Long) return (Long) v != 0L;
        if (v instanceof Number) return ((Number) v).doubleValue() != 0;
        if (v instanceof String) return !((String) v).isEmpty();
        if (v instanceof List) return !((List<?>) v).isEmpty();
        if (v instanceof java.util.Set)
            return !((java.util.Set<?>) v).isEmpty();
        return true;
    }

    private static Object norm(double d) {
        if (d == Math.floor(d) && Math.abs(d) < 9e15) return (long) d;
        return d;
    }

    // حساب صارم زي المفسر (موجة CL): num() بيحول نص رقمي "5" لرقم،
    // فكان "5" - 1 = 4 في APK وخطأ عربي في المفسر. العمليات
    // الحسابية بتقبل رقم/منطقي بس؛ التحويل الصريح مكانه رقم().
    private static double arithNum(String op, Object a, Object b) {
        if ((a instanceof Number || a instanceof Boolean)
                && (b instanceof Number || b instanceof Boolean)) {
            return num(a);
        }
        if ("%".equals(op)
                && (a instanceof String || b instanceof String)) {
            throw new RuntimeException(
                    "«%» باقي قسمة للأرقام بس، مش للنصوص");
        }
        throw new RuntimeException("مش قادر أعمل «" + op + "» بين "
                + typeOf(a) + " «" + text(a) + "» و " + typeOf(b)
                + " «" + text(b) + "»");
    }
    private static double arithNumB(String op, Object a, Object b) {
        arithNum(op, a, b);
        return num(b);
    }

    public static Object add(Object a, Object b) {
        // مسار صحيح سريع أولاً (موجة 19): حساب long دقيق من غير
        // تحويل double وتقريب — أدق من القديم فوق 9e15 وأقرب
        // للمفسر. الفيض بيرجع لسلوك double القديم.
        if (a instanceof Long && b instanceof Long) {
            long x = (Long) a, y = (Long) b, r = x + y;
            if (((x ^ r) & (y ^ r)) >= 0) return r;
            return norm(num(a) + num(b));
        }
        // مسار سريع للنصوص: من غير تحويل text() على الطرفين كل مرة.
        // (تجميع حلقة طويل بيتحول لـ StringBuilder في المولّد نفسه.)
        if (a instanceof String && b instanceof String) {
            // سقف 10 مليون زي المفسر (موجة CH): الجمع كان
            // بيعدي سقف التكرار وبيخصص بلا حد
            if ((long) ((String) a).length()
                    + ((String) b).length() > 10000000L) {
                throw new RuntimeException(
                        "النص الناتج كبير قوي (أكتر من 10 مليون حرف)");
            }
            return (String) a + (String) b;
        }
        if (a instanceof String) {
            String t = text(b);
            if ((long) ((String) a).length() + t.length()
                    > 10000000L) {
                throw new RuntimeException(
                        "النص الناتج كبير قوي (أكتر من 10 مليون حرف)");
            }
            return (String) a + t;
        }
        if (b instanceof String) {
            String t = text(a);
            if ((long) t.length() + ((String) b).length()
                    > 10000000L) {
                throw new RuntimeException(
                        "النص الناتج كبير قوي (أكتر من 10 مليون حرف)");
            }
            return t + (String) b;
        }
        if (a instanceof List && b instanceof List) {
            if ((long) ((List<?>) a).size()
                    + ((List<?>) b).size() > 10000000L) {
                throw new RuntimeException(
                        "القائمة الناتجة كبيرة قوي (أكتر من 10 مليون عنصر)");
            }
            List<Object> r = new ArrayList<>((List<?>) a); r.addAll((List<?>) b); return r;
        }
        if (a instanceof java.util.Set || b instanceof java.util.Set) {
            return setOp("|", a, b);
        }
        return norm(arithNum("+", a, b) + arithNumB("+", a, b));
    }
    public static Object sub(Object a, Object b) {
        if (a instanceof java.util.Set || b instanceof java.util.Set) {
            return setOp("-", a, b);
        }
        if (a instanceof Long && b instanceof Long) {
            long x = (Long) a, y = (Long) b, r = x - y;
            if (((x ^ y) & (x ^ r)) >= 0) return r;
        }
        return norm(arithNum("-", a, b) - arithNumB("-", a, b));
    }
    public static Object mul(Object a, Object b) {
        if (a instanceof Long && b instanceof Long) {
            long x = (Long) a, y = (Long) b;
            // جوه مدى int الناتج مضمون في long؛ بره كده double أسرع
            // ودقيق لحد 9e15، والدقيق الكامل بس فوق كده (موجة 19:
            // multiplyExact/floorMod في حلقة سخنة كانوا أبطأ).
            if (x >= Integer.MIN_VALUE && x <= Integer.MAX_VALUE
                    && y >= Integer.MIN_VALUE && y <= Integer.MAX_VALUE) {
                return x * y;
            }
            if (x >= 9000000000000000L || x <= -9000000000000000L
                    || y >= 9000000000000000L || y <= -9000000000000000L) {
                try { return Math.multiplyExact(x, y); }
                catch (ArithmeticException overflow) { /* double تحت */ }
            }
            return norm(num(a) * num(b));
        }
        // تكرار نص/قائمة (موجة 19: القائمة كانت ناقصة في Java)
        if ((a instanceof String || a instanceof List)
                && (b instanceof Number || b instanceof Boolean)) {
            return repeat(a, b);
        }
        if ((b instanceof String || b instanceof List)
                && (a instanceof Number || a instanceof Boolean)) {
            return repeat(b, a);
        }
        return norm(arithNum("*", a, b) * arithNumB("*", a, b));
    }

    private static Object repeat(Object seq, Object count) {
        // نفس دلالات المفسر: العدد صحيح (منطقي 1/0)، السالب = فاضي،
        // الكسري مرفوض، وسقف 10 مليون عنصر/حرف ضد نفاد الذاكرة.
        // العناصر نفس المراجع زي المفسر ([[0]] * 3 مشاركة).
        double d = num(count);
        // inf/nan مرفوضين زي المفسر (موجة CH): (long) inf كان
        // Long.MAX_VALUE وحلقة النص/القائمة الفاضية بتعلق للأبد
        if (!Double.isFinite(d) || d != Math.floor(d)) {
            throw new RuntimeException("مش قادر أعمل «*» بين "
                    + typeOf(seq) + " و رقم «" + text(count) + "»");
        }
        long n = (long) d;
        if (n <= 0) return seq instanceof String ? "" : new ArrayList<>();
        if (seq instanceof String) {
            if (((String) seq).isEmpty()) return "";
            String str = (String) seq;
            // قسمة مش ضرب: طول 2 × Long.MAX كان بيلف سالب
            // وبيعدي السقف لحلقة تخصيص بلا حد (موجة CL)
            if (n > 10000000L / str.length()) {
                throw new RuntimeException(
                        "الناتج كبير قوي (أكتر من 10 مليون عنصر/حرف)");
            }
            StringBuilder sb = new StringBuilder();
            for (long i = 0; i < n; i++) sb.append(str);
            return sb.toString();
        }
        List<?> list = (List<?>) seq;
        if (list.isEmpty()) return new ArrayList<>();
        if (n > 10000000L / list.size()) {
            throw new RuntimeException(
                    "الناتج كبير قوي (أكتر من 10 مليون عنصر/حرف)");
        }
        List<Object> r = new ArrayList<>();
        for (long i = 0; i < n; i++) r.addAll(list);
        return r;
    }
    public static Object div(Object a, Object b) {
        if (a instanceof Long && b instanceof Long
                && ((Long) a >= 9000000000000000L
                    || (Long) a <= -9000000000000000L
                    || (Long) b >= 9000000000000000L
                    || (Long) b <= -9000000000000000L)) {
            long x = (Long) a, y = (Long) b;
            if (y == 0) throw new RuntimeException("قسمة على صفر!");
            if (x % y == 0) return x / y;
            return (double) x / (double) y;
        }
        if (arithNumB("/", a, b) == 0) {
            throw new RuntimeException("قسمة على صفر!");
        }
        return norm(arithNum("/", a, b) / arithNumB("/", a, b));
    }
    public static Object idiv(Object a, Object b) {
        if (a instanceof Long && b instanceof Long
                && ((Long) a >= 9000000000000000L
                    || (Long) a <= -9000000000000000L
                    || (Long) b >= 9000000000000000L
                    || (Long) b <= -9000000000000000L)) {
            long y = (Long) b;
            if (y == 0) throw new RuntimeException("قسمة على صفر!");
            return Math.floorDiv((Long) a, y);
        }
        if (arithNumB("//", a, b) == 0) {
            throw new RuntimeException("قسمة على صفر!");
        }
        double q = Math.floor(
                arithNum("//", a, b) / arithNumB("//", a, b));
        // inf//2 = nan و5//inf = 0 زي المفسر (موجة CH): تحويل
        // (long) كان بيلجم inf لـ Long.MAX_VALUE بصمت، والخارج
        // الضخم المنتهي خطأ صريح زي حد الإزاحة (موجة 19)
        if (Double.isNaN(q) || Double.isInfinite(q)) {
            return Double.NaN;
        }
        if (q >= 9.3e18 || q <= -9.3e18) {
            throw new RuntimeException(
                    "«//» الناتج أكبر من أكبر رقم صحيح في التطبيق");
        }
        return (long) q;
    }
    public static Object mod(Object a, Object b) {
        // باقي أرضي (floor-mod) زي المفسر و// بالضبط: إشارة الناتج
        // من إشارة المقسوم عليه، مش باقي Java الخام (-7 % 3 = 2)
        if (a instanceof Long && b instanceof Long
                && ((Long) a >= 9000000000000000L
                    || (Long) a <= -9000000000000000L
                    || (Long) b >= 9000000000000000L
                    || (Long) b <= -9000000000000000L)) {
            long y = (Long) b;
            if (y == 0) throw new RuntimeException("قسمة على صفر!");
            return Math.floorMod((Long) a, y);
        }
        double x = arithNum("%", a, b), y = arithNumB("%", a, b);
        if (y == 0) throw new RuntimeException("قسمة على صفر!");
        return norm(x - Math.floor(x / y) * y);
    }
    public static Object neg(Object a) {
        if (a instanceof Long) {
            long x = (Long) a;
            if (x != Long.MIN_VALUE) return -x;
        }
        if (a instanceof Number || a instanceof Boolean) {
            return norm(-num(a));
        }
        throw new RuntimeException(
                "مش قادر أعكس إشارة «" + text(a) + "»");
    }

    // عمليات بتات وإزاحة (موجة 14): أعداد صحيحة، منطقي = 1/0،
    // وكسري غير صحيح مرفوض — نفس دلالات المفسر بالظبط.
    private static long bitInt(Object v, String op) {
        if (v instanceof Boolean) return (Boolean) v ? 1L : 0L;
        if (v instanceof Number) {
            double d = ((Number) v).doubleValue();
            if (d == Math.floor(d) && Math.abs(d) < 9.3e18) return (long) d;
        }
        throw new RuntimeException(
                "«" + op + "» عملية بتات على أعداد صحيحة بس، جالها «"
                + text(v) + "»");
    }
    public static Object bitAnd(Object a, Object b) {
        if (a instanceof java.util.Set || b instanceof java.util.Set) return setOp("&", a, b);
        if (a instanceof Boolean && b instanceof Boolean) {
            return (Boolean) a && (Boolean) b;
        }
        return bitInt(a, "&") & bitInt(b, "&");
    }
    public static Object bitOr(Object a, Object b) {
        if (a instanceof java.util.Set || b instanceof java.util.Set) return setOp("|", a, b);
        if (a instanceof Boolean && b instanceof Boolean) {
            return (Boolean) a || (Boolean) b;
        }
        return bitInt(a, "|") | bitInt(b, "|");
    }
    public static Object bitXor(Object a, Object b) {
        if (a instanceof java.util.Set || b instanceof java.util.Set) return setOp("^", a, b);
        if (a instanceof Boolean && b instanceof Boolean) {
            return (Boolean) a != (Boolean) b;
        }
        return bitInt(a, "^") ^ bitInt(b, "^");
    }
    public static Object bitNot(Object a) { return ~bitInt(a, "~"); }
    public static Object shiftLeft(Object a, Object b) {
        long y = bitInt(b, "<<");
        if (y < 0) throw new RuntimeException(
                "«<<» مقدار الإزاحة ماينفعش يكون سالب");
        if (y > 4096) throw new RuntimeException(
                "«<<» مقدار الإزاحة كبير قوي (أكتر من 4096)");
        long x = bitInt(a, "<<");
        // Java بتلف الإزاحة على 64 بت بصمت (1 << 64 = 1) والمفسر
        // بيطلع الرقم الضخم الحقيقي: الفيض هنا خطأ صريح بدل نتيجة
        // غلط ساكتة (حد تمثيل موثق، موجة 19).
        if (x != 0 && (y >= 64 || (x << y) >> y != x)) {
            throw new RuntimeException(
                    "«<<» الناتج أكبر من أكبر رقم صحيح في التطبيق");
        }
        return x << y;
    }
    public static Object shiftRight(Object a, Object b) {
        long y = bitInt(b, ">>");
        if (y < 0) throw new RuntimeException(
                "«>>» مقدار الإزاحة ماينفعش يكون سالب");
        if (y > 4096) throw new RuntimeException(
                "«>>» مقدار الإزاحة كبير قوي (أكتر من 4096)");
        long x = bitInt(a, ">>");
        // Java بتلف الإزاحة على 64 بت (x >> 64 = x) والمفسر بيطلع
        // -1/0 حسب الإشارة: نطابق المفسر صراحة (موجة 28).
        if (y >= 64) return x < 0 ? -1L : 0L;
        return x >> y;
    }
    // ++/--: رقم بس (منطقي مرفوض زي المفسر)
    public static Object inc(Object v, Object delta) {
        if (!(v instanceof Number) || v instanceof Boolean) {
            throw new RuntimeException(
                    "«++/--» بتشتغل على رقم، مش على «" + typeOf(v) + "»");
        }
        if (v instanceof Long && delta instanceof Long) {
            // فيض ++ كان بيلف سالب بصمت (موجة CW)؛ زي + بالظبط
            try { return Math.addExact((Long) v, (Long) delta); }
            catch (ArithmeticException overflow) { /* double تحت */ }
        }
        return norm(num(v) + num(delta));
    }
    public static Object incBack(Object updated, Object delta) {
        if (updated instanceof Long && delta instanceof Long) {
            try {
                return Math.subtractExact(
                        (Long) updated, (Long) delta);
            } catch (ArithmeticException overflow) { /* double تحت */ }
        }
        return norm(num(updated) - num(delta));
    }

    public static boolean eq(Object a, Object b) {
        return eqDeep(a, b, new java.util.IdentityHashMap<>(), 0);
    }

    // مساواة عميقة زي المفسر (موجة BW): [1]==[1.0] صح و[صح]!=[1]
    // وNaN مش بيساوي نفسه، وقيم ذاتية المرجع ما تعملش StackOverflow.
    private static boolean eqDeep(
            Object a, Object b,
            java.util.IdentityHashMap<Object, java.util.Set<Object>> seen,
            int depth) {
        // سقف عمق ضد StackOverflow (موجة CW) زي المفسر
        if (depth > 512) throw new RuntimeException(
                "التداخل عميق قوي — قلل العمق");
        if (a instanceof Double && Double.isNaN((Double) a)) return false;
        if (b instanceof Double && Double.isNaN((Double) b)) return false;
        if (a == b) return true;
        if ((a instanceof Boolean) != (b instanceof Boolean)) return false;
        if (a instanceof Number && b instanceof Number) {
            return num(a) == num(b);
        }
        if (a == null || b == null) return false;
        boolean container = a instanceof List || a instanceof Map
                || a instanceof java.util.Set;
        if (container || b instanceof List || b instanceof Map
                || b instanceof java.util.Set) {
            if (a.getClass() != b.getClass()
                    && !(a instanceof List && b instanceof List)
                    && !(a instanceof Map && b instanceof Map)
                    && !(a instanceof java.util.Set
                         && b instanceof java.util.Set)) {
                return false;
            }
            java.util.Set<Object> partners = seen.computeIfAbsent(
                    a, k -> java.util.Collections.newSetFromMap(
                            new java.util.IdentityHashMap<>()));
            if (!partners.add(b)) return true;
            try {
                if (a instanceof List) {
                    List<?> la = (List<?>) a, lb = (List<?>) b;
                    if (la.size() != lb.size()) return false;
                    for (int i = 0; i < la.size(); i++) {
                        if (!eqDeep(la.get(i), lb.get(i), seen, depth + 1)) {
                            return false;
                        }
                    }
                    return true;
                }
                if (a instanceof java.util.Set) {
                    java.util.Set<?> sa = (java.util.Set<?>) a;
                    java.util.Set<?> sb = (java.util.Set<?>) b;
                    if (sa.size() != sb.size()) return false;
                    for (Object x : sa) {
                        boolean found = false;
                        for (Object y : sb) {
                            if (eqDeep(x, y, seen, depth + 1)) { found = true; break; }
                        }
                        if (!found) return false;
                    }
                    return true;
                }
                Map<?, ?> ma = (Map<?, ?>) a, mb = (Map<?, ?>) b;
                if (ma.size() != mb.size()) return false;
                java.util.List<Map.Entry<?, ?>> rest =
                        new ArrayList<>(mb.entrySet());
                for (Map.Entry<?, ?> e : ma.entrySet()) {
                    boolean found = false;
                    for (int i = 0; i < rest.size(); i++) {
                        Map.Entry<?, ?> other = rest.get(i);
                        if (eqDeep(e.getKey(), other.getKey(), seen, depth + 1)
                                && eqDeep(e.getValue(),
                                          other.getValue(), seen, depth + 1)) {
                            rest.remove(i);
                            found = true;
                            break;
                        }
                    }
                    if (!found) return false;
                }
                return true;
            } finally {
                partners.remove(b);
            }
        }
        return a.equals(b);
    }
    /** علامة قيمة مربوطة (...باقي/**خيارات) في نداء لامبدا معروف،
     *  عشان تتميز عن قيمة خام في نداء ديناميكي. */
    public static final class BoundValue {
        public final Object value;
        public BoundValue(Object value) { this.value = value; }
    }
    public static Object boundValue(Object value) {
        return new BoundValue(value);
    }
    public static Object kwOnlyMissing(String owner, String param) {
        throw new RuntimeException(
                "«" + owner + "» ناقصه قيمة المعامل «" + param
                + "» (دي مسماة بس: " + param + " = ...)");
    }
    public static Object cmpOp(Object a, Object b, String op) {
        if (a instanceof java.util.Set || b instanceof java.util.Set) {
            return setCmp(a, b, op);
        }
        if ((a instanceof Double && Double.isNaN((Double) a))
                || (b instanceof Double && Double.isNaN((Double) b))) {
            return false;  // NaN: كل المقارنات غلط زي المفسر
        }
        int c = strictCmp(a, b, op, 0);
        if (c == 2) return false;  // NaN جوه قائمة
        switch (op) {
            case "<": return c < 0;
            case ">": return c > 0;
            case "<=": return c <= 0;
            default: return c >= 0;
        }
    }
    // مقارنة «<» الصارمة زي المفسر، منفصلة عن cmp بتاعة الفرز:
    // رقم/منطقي عددياً، نص/نص، قائمة/قائمة معجمياً، وغير كده خطأ
    // عربي — cmp القديمة كانت بترتب الأنواع المختلطة بصمت في APK.
    private static int strictCmp(Object a, Object b, String op,
                                 int depth) {
        if (depth > 512) throw new RuntimeException(
                "التداخل عميق قوي — قلل العمق");
        boolean aNum = a instanceof Number || a instanceof Boolean;
        boolean bNum = b instanceof Number || b instanceof Boolean;
        if (aNum && bNum) {
            if (a instanceof Long && b instanceof Long) {
                return Long.compare((Long) a, (Long) b);
            }
            return Double.compare(num(a), num(b));
        }
        if (a instanceof String && b instanceof String) {
            return cmpText((String) a, (String) b);
        }
        if (a instanceof List && b instanceof List) {
            List<?> la = (List<?>) a, lb = (List<?>) b;
            int shared = Math.min(la.size(), lb.size());
            for (int i = 0; i < shared; i++) {
                if (!eq(la.get(i), lb.get(i))) {
                    Object x = la.get(i), y = lb.get(i);
                    if ((x instanceof Double && Double.isNaN((Double) x))
                            || (y instanceof Double
                                && Double.isNaN((Double) y))) {
                        return 2;
                    }
                    return strictCmp(x, y, op, depth + 1);
                }
            }
            return Integer.compare(la.size(), lb.size());
        }
        throw new RuntimeException(
                "مش قادر أعمل «" + op + "» بين " + typeOf(a)
                + " «" + text(a) + "» و " + typeOf(b)
                + " «" + text(b) + "»");
    }
    // مقارنة نصوص بنقاط الترميز زي المفسر (موجة DD):
    // String.compareTo بيقارن وحدات UTF-16 فحرف بره BMP
    // (\uD800\uDC00) كان أصغر من \uE000 في APK وأكبر في المفسر.
    static int cmpText(String a, String b) {
        int[] pa = a.codePoints().toArray();
        int[] pb = b.codePoints().toArray();
        int shared = Math.min(pa.length, pb.length);
        for (int i = 0; i < shared; i++) {
            if (pa[i] != pb[i]) return Integer.compare(pa[i], pb[i]);
        }
        return Integer.compare(pa.length, pb.length);
    }
    public static int cmp(Object a, Object b) {
        if (a instanceof java.util.Set && b instanceof java.util.Set) {
            // <= جزئي، >= شامل، < جزئي صارم: cmp بيرجع -1/0/1
            // بحيث مقارنات المولد (<0, <=0...) تطلع صح
            boolean sub = setSubset(a, b), sup = setSubset(b, a);
            if (sub && sup) return 0;
            if (sub) return -1;
            if (sup) return 1;
            // لا جزئي ولا شامل: <= و>= و< و> كلها غلط — cmp واحد
            // مايقدرش يعبر، فالمولد بيستخدم setCmp للطقم
            return 2;
        }
        // نفس ترتيب مفتاح فرز المفسر: أرقام، بعدين نصوص، بعدين منطقي
        int ra = a instanceof Number ? 0 : a instanceof Boolean ? 2 : 1;
        int rb = b instanceof Number ? 0 : b instanceof Boolean ? 2 : 1;
        if (ra != rb) return Integer.compare(ra, rb);
        if (ra == 0) {
            if (a instanceof Long && b instanceof Long) {
                return Long.compare((Long) a, (Long) b);
            }
            return Double.compare(num(a), num(b));
        }
        if (ra == 2) return Boolean.compare((Boolean) a, (Boolean) b);
        return cmpText(text(a), text(b));
    }

    /** شريحة ق[بداية:نهاية:خطوة] لقائمة/نص: نهاية مش شاملة، سالب من
     *  الآخر، بره الحدود بيتلجم (دلالات بايثون/المفسر بالظبط). */
    public static Object slice(Object obj, Object start, Object end,
                               Object step) {
        int st = sliceBound(step, 1);
        if (st == 0) {
            throw new RuntimeException("خطوة الشريحة ماينفعش تكون صفر");
        }
        if (obj instanceof List) {
            List<?> list = (List<?>) obj;
            int[] range = sliceRange(list.size(), start, end, st);
            List<Object> out = new ArrayList<>();
            for (int i = range[0]; st > 0 ? i < range[1] : i > range[1];
                 i += st) {
                out.add(list.get(i));
            }
            return out;
        }
        if (obj instanceof String) {
            int[] points = ((String) obj).codePoints().toArray();
            int[] range = sliceRange(points.length, start, end, st);
            StringBuilder sb = new StringBuilder();
            for (int i = range[0]; st > 0 ? i < range[1] : i > range[1];
                 i += st) {
                sb.appendCodePoint(points[i]);
            }
            return sb.toString();
        }
        throw new RuntimeException(
                "الشريحة [أ:ب] بتشتغل على قائمة أو نص، مش على «"
                + typeOf(obj) + "»");
    }

    public static Object safeSlice(Object obj, Object start, Object end,
                                   Object step) {
        return obj == null ? null : slice(obj, start, end, step);
    }

    private static int sliceBound(Object value, int fallback) {
        if (value == null) return fallback;
        if (!(value instanceof Number)) {
            throw new RuntimeException(
                    "حدود الشريحة لازم تكون أرقام صحيحة، جالها «"
                    + text(value) + "»");
        }
        double d = ((Number) value).doubleValue();
        // inf كان بيتلجم لآخر الشريحة بصمت والمفسر بيرفضه
        // (موجة CW): floor(inf) == inf فكان بيعدي الفحص
        if (!Double.isFinite(d) || d != Math.floor(d)) {
            throw new RuntimeException(
                    "حدود الشريحة لازم تكون أرقام صحيحة، جالها «"
                    + text(value) + "»");
        }
        if (d > Integer.MAX_VALUE) return Integer.MAX_VALUE;
        if (d < Integer.MIN_VALUE) return Integer.MIN_VALUE;
        return (int) d;
    }

    private static int[] sliceRange(int size, Object start, Object end,
                                    int step) {
        // تطبيع بايثون: خطوة موجبة حدودها [0, size]، سالبة [-1, size-1].
        // النهاية المحذوفة مع خطوة سالبة هي الحارس -1 نفسه (قبل أول
        // عنصر)، مش -1 الصريحة اللي معناها آخر عنصر.
        int lo = step > 0 ? 0 : -1;
        int hi = step > 0 ? size : size - 1;
        int from;
        if (start == null) {
            from = step > 0 ? lo : hi;
        } else {
            from = sliceBound(start, 0);
            if (from < 0) from += size;
            from = Math.max(lo, Math.min(hi, from));
        }
        int to;
        if (end == null) {
            to = step > 0 ? hi : lo;
        } else {
            to = sliceBound(end, 0);
            if (to < 0) to += size;
            to = Math.max(lo, Math.min(hi, to));
        }
        return new int[]{from, to};
    }

    public static List<Object> list(Object... items) {
        List<Object> l = new ArrayList<>();
        for (Object i : items) l.add(i);
        return l;
    }
    // انتشار ...قائمة (موجة 14): علامة داخلية بتتفك في listSpread/
    // spreadArgs، وقاموس في spreadMap/mapSpread.
    private static final class Spread {
        final List<Object> items;
        Spread(List<Object> items) { this.items = items; }
    }
    private static final class SpreadMap {
        final Map<?, ?> map;
        SpreadMap(Map<?, ?> map) { this.map = map; }
    }
    public static Object spread(Object v) {
        if (v instanceof List) {
            return new Spread(new ArrayList<>((List<?>) v));
        }
        if (v instanceof String) {
            List<Object> chars = new ArrayList<>();
            ((String) v).codePoints().forEach(
                    cp -> chars.add(new String(Character.toChars(cp))));
            return new Spread(chars);
        }
        if (v instanceof Map) {
            return new Spread(new ArrayList<>(((Map<?, ?>) v).keySet()));
        }
        if (v instanceof java.util.Set) {
            return new Spread(new ArrayList<>((java.util.Set<?>) v));
        }
        if (v instanceof AsyncGenerator) {
            throw new RuntimeException(
                "الانتشار (...قيمة) مايشتغلش على مولد غير متزامن "
                + "— اجمعه الأول بـ انتظر م.الى_قائمة() وبعدين "
                + "انشر القائمة");
        }
        if (v instanceof Generator) {
            return new Spread(((Generator) v).drain());
        }
        throw new RuntimeException(
                "الانتشار (...قيمة) بيشتغل على قائمة أو مدى أو نص أو "
                + "قاموس أو طقم أو مولد، مش على «" + typeOf(v) + "»");
    }
    public static List<Object> listSpread(Object... items) {
        List<Object> out = new ArrayList<>();
        for (Object item : items) {
            if (item instanceof Spread) out.addAll(((Spread) item).items);
            else out.add(item);
        }
        return out;
    }
    public static Object[] spreadArgs(Object... items) {
        return listSpread(items).toArray();
    }
    public static List<Object> listFrom(Object[] args, int from) {
        List<Object> out = new ArrayList<>();
        for (int i = from; i < args.length; i++) out.add(args[i]);
        return out;
    }
    public static Object spreadMap(Object v) {
        if (!(v instanceof Map)) {
            throw new RuntimeException(
                    "انتشار القاموس {...قيمة} محتاج قاموس، مش «"
                    + typeOf(v) + "»");
        }
        return new SpreadMap((Map<?, ?>) v);
    }
    // مفتاح قاموس صالح: نص/رقم/فاضي بس (موجة 35) — المنطقي
    // والقائمة والقاموس والطقم مرفوضين زي المفسر بالظبط،
    // بدل ما المنطقي يندمج مع 1 هناك ويفضل منفصل هنا
    public static Object checkDictKey(Object key) {
        if (key instanceof Boolean || key instanceof List
                || key instanceof Map
                || key instanceof java.util.Set) {
            throw new RuntimeException(
                    "مفتاح القاموس لازم يكون نص أو رقم أو فاضي، "
                    + "مش «" + typeOf(key) + "» — المنطقي والقائمة "
                    + "والقاموس والطقم ماينفعوش مفاتيح");
        }
        if (key instanceof Double) {
            double d = (Double) key;
            if (Double.isNaN(d)) {
                // زي المفسر: NaN مش بيساوي نفسه (موجة CC)
                throw new RuntimeException(
                        "مفتاح القاموس ماينفعش يكون nan لأنه مش "
                        + "بيساوي نفسه");
            }
            // تطبيع 1.0 -> 1: المفسر بيعتبرهم نفس المفتاح،
            // وHashMap هنا كان بيفرق Long عن Double (موجة CC)
            if (d == Math.floor(d) && Math.abs(d) < 9.3e18) {
                return (long) d;
            }
        }
        return key;
    }
    public static Map<Object, Object> mapSpread(Object... kv) {
        Map<Object, Object> m = new LinkedHashMap<>();
        for (int i = 0; i + 1 < kv.length; i += 2) {
            if (kv[i] instanceof SpreadMap) {
                for (Map.Entry<?, ?> e
                        : ((SpreadMap) kv[i]).map.entrySet()) {
                    m.put(checkDictKey(e.getKey()), e.getValue());
                }
            } else {
                m.put(checkDictKey(kv[i]), kv[i + 1]);
            }
        }
        return m;
    }
    // تفكيك قائمة: عدد ثابت بالظبط أو ...باقي (restIndex >= 0)
    public static List<Object> destructureList(Object v, int count,
                                               int restIndex) {
        List<Object> items;
        if (v instanceof List) {
            items = new ArrayList<>((List<?>) v);
        } else if (v instanceof String) {
            items = new ArrayList<>();
            ((String) v).codePoints().forEach(
                    cp -> items.add(new String(Character.toChars(cp))));
        } else if (v instanceof java.util.Set) {
            items = new ArrayList<>((java.util.Set<?>) v);
        } else if (v instanceof AsyncGenerator) {
            throw new RuntimeException(
                "التفكيك مايشتغلش على مولد غير متزامن — اجمعه "
                + "الأول بـ انتظر م.الى_قائمة()");
        } else if (v instanceof Generator) {
            Generator gen = (Generator) v;
            items = new ArrayList<>();
            int want = restIndex >= 0 ? Integer.MAX_VALUE : count + 1;
            while (items.size() < want) {
                Generator.Step step = gen.resume("next", null);
                if (step.done) break;
                items.add(step.value);
            }
        } else if (v instanceof Map) {
            throw new RuntimeException(
                    "تفكيك القائمة ماينفعش على قاموس — استخدم "
                    + "متغير {مفتاح} = قاموس");
        } else {
            throw new RuntimeException(
                    "الانتشار (...قيمة) بيشتغل على قائمة أو مدى أو نص أو "
                    + "قاموس، مش على «" + typeOf(v) + "»");
        }
        int fixed = restIndex >= 0 ? count - 1 : count;
        if (restIndex >= 0 && items.size() < fixed) {
            throw new RuntimeException(
                    "التفكيك محتاج " + fixed + " عنصر على الأقل، "
                    + "القائمة فيها " + items.size());
        }
        if (restIndex < 0 && items.size() != count) {
            throw new RuntimeException(
                    "التفكيك محتاج " + count + " عنصر بالظبط، "
                    + "القائمة فيها " + items.size()
                    + " — ضيف ...باقي لو الزيادة مقصودة أو _ للتخطي");
        }
        List<Object> out = new ArrayList<>();
        for (int i = 0; i < count; i++) {
            if (i == restIndex) {
                out.add(new ArrayList<>(
                        items.subList(i, items.size())));
            } else {
                out.add(items.get(i));
            }
        }
        return out;
    }
    public static Object requireMap(Object v) {
        if (!(v instanceof Map)) {
            throw new RuntimeException(
                    "تفكيك القاموس محتاج قاموس، مش «" + typeOf(v) + "»");
        }
        return v;
    }
    public static Map<Object, Object> dictRest(Object v,
                                               Object... usedKeys) {
        Map<Object, Object> out = new LinkedHashMap<>();
        java.util.Set<Object> used =
                new java.util.HashSet<>(java.util.Arrays.asList(usedKeys));
        for (Map.Entry<?, ?> e : ((Map<?, ?>) v).entrySet()) {
            if (!used.contains(e.getKey())) out.put(e.getKey(), e.getValue());
        }
        return out;
    }
    public static Map<Object, Object> map(Object... kv) {
        Map<Object, Object> m = new LinkedHashMap<>();
        for (int i = 0; i + 1 < kv.length; i += 2) {
            m.put(checkDictKey(kv[i]), kv[i + 1]);
        }
        return m;
    }
    // فهرس صحيح بس: 1.5 مش بيتلجم لـ1 بصمت (زي المفسر بالظبط)
    private static int indexOf(Object key, int size) {
        // رقم/منطقي بس: النص الرقمي «1» كان بيتحول بـnum()
        // ويتقبل هنا ويترفض في المفسر (موجة CC)
        if (!(key instanceof Number) && !(key instanceof Boolean)) {
            throw new RuntimeException(
                    "مفيش عنصر " + text(key) + " هنا");
        }
        double d = num(key);
        if (d != Math.floor(d)) {
            throw new RuntimeException("مفيش عنصر " + text(key) + " هنا");
        }
        long i = (long) d;
        if (i < 0) i += size;
        if (i < 0 || i >= size) {
            throw new RuntimeException("مفيش عنصر " + text(key) + " هنا");
        }
        return (int) i;
    }
    @SuppressWarnings("unchecked")
    public static Object get(Object obj, Object key) {
        if (obj instanceof List) {
            List<Object> l = (List<Object>) obj;
            return l.get(indexOf(key, l.size()));
        }
        if (obj instanceof Map) {
            key = checkDictKey(key);
            Map<Object, Object> m = (Map<Object, Object>) obj;
            // مفتاح مش موجود خطأ عربي زي المفسر، مش فاضي بصمت
            // (القيمة الفاضية المخزنة فعلاً بتترجع عادي)
            if (!m.containsKey(key)) {
                throw new RuntimeException(
                        "مفيش عنصر '" + text(key) + "' هنا");
            }
            return m.get(key);
        }
        if (obj instanceof String) {
            // فهرسة بنقاط الترميز زي المفسر والشرائح: الإيموجي حرف واحد
            int[] points = ((String) obj).codePoints().toArray();
            return new String(Character.toChars(
                    points[indexOf(key, points.length)]));
        }
        if (obj != null && key instanceof String) {
            // نسخة صنف بمفتاح نصي ديناميكي (س[متغير]): الحقل في
            // Java مموه v_<md5 الاسم> زي codegen بالظبط، فبنحسبه
            // هنا ونقراه بانعكاس — زي المفسر اللي بيقرا الحقل بالاسم
            java.lang.reflect.Field f = memberField(obj, (String) key);
            if (f != null) {
                try { return f.get(obj); } catch (Exception ignored) { }
            }
            Object dyn = dynGet(obj, (String) key);
            if (dyn != DYN_MISSING) return dyn;
        }
        throw new RuntimeException("مفيش عنصر «" + text(key) + "» هنا");
    }
    // سمات ديناميكية: المفسر بيقبل ع.جديد = 5 على نسخة صنف حتى
    // لو الحقل مش معلن، فبنخزنها بره النسخة بمفتاح ضعيف
    private static final Object DYN_MISSING = new Object();
    private static final java.util.Map<Object, java.util.Map<String, Object>>
            DYN_ATTRS = java.util.Collections.synchronizedMap(
                    new java.util.WeakHashMap<>());

    public static Object dynGet(Object obj, String name) {
        java.util.Map<String, Object> attrs = DYN_ATTRS.get(obj);
        if (attrs != null && attrs.containsKey(name)) {
            return attrs.get(name);
        }
        return DYN_MISSING;
    }

    public static boolean dynHas(Object obj, String name) {
        return dynGet(obj, name) != DYN_MISSING;
    }

    public static Object dynPut(Object obj, String name, Object value) {
        DYN_ATTRS.computeIfAbsent(obj,
                k -> new java.util.HashMap<>()).put(name, value);
        return value;
    }

    // حقل عضو بالاسم العربي: الاسم نفسه (إنجليزي) أو v_<أول 6 من md5>
    private static java.lang.reflect.Field memberField(Object obj,
                                                       String name) {
        String[] candidates = {name, "v_" + md5Prefix(name)};
        for (String candidate : candidates) {
            for (Class<?> cls = obj.getClass(); cls != null;
                    cls = cls.getSuperclass()) {
                try {
                    java.lang.reflect.Field f =
                            cls.getDeclaredField(candidate);
                    f.setAccessible(true);
                    return f;
                } catch (Exception ignored) { }
            }
        }
        return null;
    }
    private static String md5Prefix(String name) {
        try {
            byte[] digest = java.security.MessageDigest.getInstance("MD5")
                    .digest(name.getBytes(
                            java.nio.charset.StandardCharsets.UTF_8));
            StringBuilder sb = new StringBuilder();
            for (int i = 0; i < 3; i++) {
                sb.append(String.format("%02x", digest[i]));
            }
            return sb.toString();
        } catch (Exception e) {
            return "";
        }
    }
    @SuppressWarnings("unchecked")
    public static void set(Object obj, Object key, Object val) {
        if (obj instanceof List) {
            List<Object> l = (List<Object>) obj;
            try {
                l.set(indexOf(key, l.size()), val);
            } catch (RuntimeException e) {
                throw new RuntimeException(
                        "مش قادر أعين العنصر " + text(key));
            }
        } else if (obj instanceof Map) {
            Map<Object, Object> m = (Map<Object, Object>) obj;
            Object k = checkDictKey(key);
            if (m.size() >= 10000000 && !m.containsKey(k)) {
                throw new RuntimeException(
                        "القاموس الناتج كبير قوي (أكتر من 10 مليون عنصر)");
            }
            m.put(k, val);
        } else if (obj != null && key instanceof String
                && memberField(obj, (String) key) != null) {
            try {
                memberField(obj, (String) key).set(obj, val);
            } catch (Exception e) {
                throw new RuntimeException("مش قادر أعين العنصر ده");
            }
        } else if (obj != null && key instanceof String
                && !(obj instanceof String)) {
            dynPut(obj, (String) key, val);
        } else throw new RuntimeException("مش قادر أعين العنصر ده");
    }
    public static Object len(Object v) {
        if (v instanceof AsyncGenerator) {
            throw new RuntimeException(
                "المولد غير المتزامن طوله مش معروف قبل ما يخلص "
                + "— حوله قائمة بـ انتظر م.الى_قائمة() لو متأكد "
                + "إنه بيخلص");
        }
        if (v instanceof Generator) {
            throw new RuntimeException(
                "المولد الكسول طوله مش معروف قبل ما يخلص — "
                + "حوله قائمة بـ قائمة(م) لو متأكد إنه بيخلص");
        }
        if (v instanceof java.util.Set)
            return (long) ((java.util.Set<?>) v).size();
        if (v instanceof List) return (long) ((List<?>) v).size();
        if (v instanceof Map) return (long) ((Map<?, ?>) v).size();
        if (v instanceof String) {
            String s = (String) v;
            return (long) s.codePointCount(0, s.length());
        }
        throw new RuntimeException("«طول» بتشتغل على قائمة أو نص أو قاموس "
                + "أو مدى، مش على " + text(v));
    }
    @SuppressWarnings("unchecked")
    public static Object append(Object list, Object val) {
        if (list instanceof java.util.Set) {
            setAdd(list, val);
            return list;
        }
        if (!(list instanceof List)) {
            throw new RuntimeException(
                    "«ضيف» بتضيف لقائمة أو طقم بس، مش لـ " + text(list));
        }
        // سقف النمو التدريجي 10 مليون زي المفسر (موجة DL)
        if (((List<?>) list).size() >= 10000000) {
            throw new RuntimeException(
                    "القائمة الناتجة كبيرة قوي (أكتر من 10 مليون عنصر)");
        }
        ((List<Object>) list).add(val);
        return list;
    }
    // ---------- طقم (موجة 30): LinkedHashSet بمساواة سهل ----------
    public static java.util.Set<Object> newSet() {
        return new java.util.LinkedHashSet<>();
    }
    public static boolean setContains(Object set, Object val) {
        for (Object x : (java.util.Set<?>) set) if (eq(x, val)) return true;
        return false;
    }
    public static boolean setAdd(Object set, Object val) {
        if (setContains(set, val)) return false;
        if (((java.util.Set<?>) set).size() >= 10000000) {
            throw new RuntimeException(
                    "الطقم الناتج كبير قوي (أكتر من 10 مليون عنصر)");
        }
        @SuppressWarnings("unchecked")
        java.util.Set<Object> s = (java.util.Set<Object>) set;
        s.add(val);
        return true;
    }
    public static boolean setDiscard(Object set, Object val) {
        java.util.Iterator<?> it = ((java.util.Set<?>) set).iterator();
        while (it.hasNext()) {
            if (eq(it.next(), val)) { it.remove(); return true; }
        }
        return false;
    }
    public static boolean setSubset(Object a, Object b) {
        for (Object x : (java.util.Set<?>) a)
            if (!setContains(b, x)) return false;
        return true;
    }
    public static Object setCmp(Object a, Object b, String op) {
        if (!(a instanceof java.util.Set)
                || !(b instanceof java.util.Set)) {
            throw new RuntimeException(
                    "عملية الطقم «" + op + "» محتاجة طقمين، جالها «"
                    + typeOf(a) + "» و«" + typeOf(b)
                    + "» — حول القائمة بـ طقم(قائمة) الأول");
        }
        boolean sub = setSubset(a, b), sup = setSubset(b, a);
        switch (op) {
            case "<=": return sub;
            case ">=": return sup;
            case "<": return sub && !sup;
            case ">": return sup && !sub;
            default: throw new RuntimeException("مقارنة طقم مش معروفة");
        }
    }
    public static Object setOp(String op, Object a, Object b) {
        if (!(a instanceof java.util.Set)
                || !(b instanceof java.util.Set)) {
            throw new RuntimeException(
                    "عملية الطقم «" + op + "» محتاجة طقمين، جالها «"
                    + typeOf(a) + "» و«" + typeOf(b)
                    + "» — حول القائمة بـ طقم(قائمة) الأول");
        }
        java.util.Set<Object> out = newSet();
        java.util.Set<?> sa = (java.util.Set<?>) a;
        java.util.Set<?> sb = (java.util.Set<?>) b;
        if (op.equals("|")) {
            for (Object x : sa) setAdd(out, x);
            for (Object x : sb) setAdd(out, x);
        } else if (op.equals("&")) {
            for (Object x : sa) if (setContains(b, x)) setAdd(out, x);
        } else if (op.equals("-")) {
            for (Object x : sa) if (!setContains(b, x)) setAdd(out, x);
        } else if (op.equals("^")) {
            for (Object x : sa) if (!setContains(b, x)) setAdd(out, x);
            for (Object x : sb) if (!setContains(a, x)) setAdd(out, x);
        } else {
            throw new RuntimeException("«" + op + "» مابتشتغلش على طقم");
        }
        return out;
    }
    /** حرفي طقم {1} — القيم نفسها دايماً، مش تحويل (طقم(قائمة)). */
    public static Object setLiteral(Object... args) {
        java.util.Set<Object> out = newSet();
        for (Object v : args) setAdd(out, v);
        return out;
    }

    public static Object setOf(Object... args) {
        java.util.Set<Object> out = newSet();
        if (args.length == 0) return out;
        if (args.length == 1) {
            Object v = args[0];
            if (v instanceof java.util.Set) {
                for (Object x : (java.util.Set<?>) v) setAdd(out, x);
                return out;
            }
            if (v instanceof List) {
                for (Object x : (List<?>) v) setAdd(out, x);
                return out;
            }
            if (v instanceof Map) {
                for (Object x : ((Map<?, ?>) v).keySet()) setAdd(out, x);
                return out;
            }
            if (v instanceof String) {
                ((String) v).codePoints().forEach(cp ->
                        setAdd(out, new String(Character.toChars(cp))));
                return out;
            }
            if (v instanceof AsyncGenerator) {
                throw new RuntimeException(
                    "«طقم» مايحولش مولد غير متزامن — اجمعه بـ "
                    + "انتظر م.الى_قائمة() وبعدين طقم(القائمة)");
            }
            if (v instanceof Generator) {
                for (Object x : ((Generator) v).drain()) setAdd(out, x);
                return out;
            }
            throw new RuntimeException(
                    "«طقم» بيحول قائمة أو طقم أو نص أو قاموس أو مدى أو مولد، مش "
                    + text(v));
        }
        for (Object x : args) setAdd(out, x);
        return out;
    }
    public static Object listOf(Object... args) {
        List<Object> out = new ArrayList<>();
        if (args.length == 0) return out;
        if (args.length == 1) {
            Object v = args[0];
            if (v instanceof java.util.Set) {
                out.addAll((java.util.Set<?>) v);
                return out;
            }
            if (v instanceof List) {
                out.addAll((List<?>) v);
                return out;
            }
            if (v instanceof Map) {
                out.addAll(((Map<?, ?>) v).keySet());
                return out;
            }
            if (v instanceof String) {
                ((String) v).codePoints().forEach(cp ->
                        out.add(new String(Character.toChars(cp))));
                return out;
            }
            if (v instanceof AsyncGenerator) {
                throw new RuntimeException(
                    "«قائمة» ماتحولش مولد غير متزامن — استخدم "
                    + "انتظر م.الى_قائمة()");
            }
            if (v instanceof Generator) {
                out.addAll(((Generator) v).drain());
                return out;
            }
            throw new RuntimeException(
                    "«قائمة» بتحول طقم أو قائمة أو نص أو قاموس أو مدى أو مولد، مش "
                    + text(v));
        }
        for (Object x : args) out.add(x);
        return out;
    }
    /** طرق الطقم بالاسم العربي/الإنجليزي (ضيف/احذف/اتحاد...). */
    public static Object setMethod(Object set, String name, Object... args) {
        switch (name) {
            case "ضيف": case "اضف": case "أضف": case "add":
                setAdd(set, args[0]); return set;
            case "احذف": case "شيل": case "discard": case "remove":
                return setDiscard(set, args[0]);
            case "امسح": case "فرغ": case "clear":
                ((java.util.Set<?>) set).clear(); return set;
            case "اتحاد": case "union":
                return setOp("|", set, asSet(args[0], name));
            case "تقاطع": case "intersection":
                return setOp("&", set, asSet(args[0], name));
            case "فرق": case "difference":
                return setOp("-", set, asSet(args[0], name));
            case "فرق_متماثل": case "symmetric_difference":
                return setOp("^", set, asSet(args[0], name));
            case "جزئي_من": case "issubset":
                return setSubset(set, asSet(args[0], name));
            case "يحتوي_الكل": case "issuperset":
                return setSubset(asSet(args[0], name), set);
            case "الى_قائمة": case "قائمة": case "to_list":
                return new ArrayList<>((java.util.Set<?>) set);
            case "نسخة": case "copy": {
                java.util.Set<Object> out = newSet();
                for (Object x : (java.util.Set<?>) set) setAdd(out, x);
                return out;
            }
            default:
                throw new RuntimeException(
                        "الطقم مفيهوش «" + name + "»");
        }
    }
    private static Object asSet(Object v, String name) {
        if (v instanceof java.util.Set) return v;
        if (v instanceof List) return setOf(v);
        throw new RuntimeException(
                "«" + name + "» على طقم بتاخد طقم أو قائمة، جالها «"
                + typeOf(v) + "»");
    }
    public static Object typeOf(Object v) {
        if (v == null) return "فاضي";
        if (v instanceof Number) return "رقم";
        if (v instanceof String) return "نص";
        if (v instanceof Boolean) return "منطقي";
        if (v instanceof java.util.Set) return "طقم";
        if (v instanceof List) return "قائمة";
        if (v instanceof Map
                && Boolean.TRUE.equals(((Map<?, ?>) v).get("__result")))
            return "نتيجة";
        if (v instanceof Map) return "قاموس";
        if (v instanceof AsyncGenerator) return "مولد_غير_متزامن";
        if (v instanceof Generator) return "مولد";
        return "عنصر واجهة";
    }
    public static List<Object> range(Object... a) {
        // نفس دلالات المفسر بالضبط (موجة CC): 1..3 قيم أرقام
        // منتهية بس (المنطقي/النص مرفوض)، خطوة اختيارية ممكن
        // تكون سالبة، وسقف 10 مليون قيمة ضد نفاد الذاكرة.
        // قبل كده الخطوة كانت بتتتجاهل (مدى(5,0,-1) = [])
        // والضخم كان بيخصص لحد OOM.
        if (a.length < 1 || a.length > 3) {
            throw new RuntimeException(
                    "الدالة «مدى» بتاخد من 1 لـ 3 قيم، جالها "
                    + a.length);
        }
        long[] v = new long[a.length];
        for (int i = 0; i < a.length; i++) {
            if (!(a[i] instanceof Number)) {
                throw new RuntimeException("«مدى» بتاخد أرقام بس");
            }
            double d = ((Number) a[i]).doubleValue();
            if (!Double.isFinite(d)) {
                throw new RuntimeException(
                        "«مدى» بتاخد أرقام منتهية بس");
            }
            v[i] = (long) d;
        }
        long from = a.length > 1 ? v[0] : 0;
        long to = a.length > 1 ? v[1] : v[0];
        long step = a.length > 2 ? v[2] : 1;
        if (step == 0) {
            throw new RuntimeException(
                    "خطوة «مدى» ماينفعش تكون صفر");
        }
        // رفض قبل التخصيص (موجة CS): مدى(1e100) كان بيبني 10
        // مليون عنصر قبل ما السقف يتشاف. التقدير بـdouble كافي
        // للرفض المبكر، وفحص الحلقة تحت لسه الحارس الدقيق
        double span = step > 0 ? (double) to - (double) from
                               : (double) from - (double) to;
        if (span > 0 && span / Math.abs((double) step) > 10000000.0) {
            throw new RuntimeException(
                    "«مدى» كبير قوي (أكتر من 10 مليون قيمة)");
        }
        List<Object> l = new ArrayList<>();
        for (long i = from; step > 0 ? i < to : i > to; i += step) {
            l.add(i);
            if (l.size() > 10000000) {
                throw new RuntimeException(
                        "«مدى» كبير قوي (أكتر من 10 مليون قيمة)");
            }
        }
        return l;
    }
    public static Object print(Object... args) {
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < args.length; i++) {
            if (i > 0) sb.append(" ");
            sb.append(text(args[i]));
        }
        Log.i("Sahl", sb.toString());
        if (activity != null) {
            String msg = sb.toString();
            activity.runOnUiThread(() -> Toast.makeText(activity, msg, Toast.LENGTH_SHORT).show());
        }
        return null;
    }

    // ---------- deep Android APIs (normal permissions apply) ----------
    public static Object vibrate(Object ms) {
        if (activity == null) return null;
        Vibrator v = (Vibrator) activity.getSystemService(Context.VIBRATOR_SERVICE);
        if (v != null) {
            long t = (long) num(ms);
            if (Build.VERSION.SDK_INT >= 26)
                v.vibrate(VibrationEffect.createOneShot(t, VibrationEffect.DEFAULT_AMPLITUDE));
            else v.vibrate(t);
        }
        return null;
    }

    public static Object notify(Object title, Object body) {
        if (activity == null) return null;
        NotificationManager nm = (NotificationManager) activity.getSystemService(Context.NOTIFICATION_SERVICE);
        if (nm == null) return null;
        if (Build.VERSION.SDK_INT >= 26) {
            nm.createNotificationChannel(new NotificationChannel(
                    "sahl", "إشعارات سهل", NotificationManager.IMPORTANCE_DEFAULT));
        }
        android.app.Notification.Builder b = Build.VERSION.SDK_INT >= 26
                ? new android.app.Notification.Builder(activity, "sahl")
                : new android.app.Notification.Builder(activity);
        b.setSmallIcon(android.R.drawable.ic_dialog_info)
         .setContentTitle(text(title)).setContentText(text(body)).setAutoCancel(true);
        nm.notify((int) (System.currentTimeMillis() % 100000), b.build());
        return null;
    }

    public static Object deviceInfo() {
        StringBuilder sb = new StringBuilder();
        sb.append(Build.MANUFACTURER).append(" ").append(Build.MODEL);
        sb.append("\nأندرويد ").append(Build.VERSION.RELEASE)
          .append(" (API ").append(Build.VERSION.SDK_INT).append(")");
        sb.append("\nالمعالج: ").append(Build.SUPPORTED_ABIS.length > 0 ? Build.SUPPORTED_ABIS[0] : "?");
        if (activity != null) {
            BatteryManager bm = (BatteryManager) activity.getSystemService(Context.BATTERY_SERVICE);
            if (bm != null)
                sb.append("\nالبطارية: ")
                  .append(bm.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY)).append("%");
            android.app.ActivityManager am =
                    (android.app.ActivityManager) activity.getSystemService(Context.ACTIVITY_SERVICE);
            if (am != null) {
                android.app.ActivityManager.MemoryInfo mi = new android.app.ActivityManager.MemoryInfo();
                am.getMemoryInfo(mi);
                sb.append("\nالرام الكلية: ").append(mi.totalMem / (1024 * 1024)).append(" ميجا");
            }
        }
        return sb.toString();
    }

    /** Ask for a runtime permission by Sahl name, e.g. اطلب_اذن("اشعارات"). */
    public static Object requestPermission(Object name) {
        if (activity == null) return false;
        String p = permissionFor(text(name));
        if (p == null) return false;
        if (Build.VERSION.SDK_INT >= 23 &&
                activity.checkSelfPermission(p) != PackageManager.PERMISSION_GRANTED) {
            activity.requestPermissions(new String[]{p}, 1001);
            return false;
        }
        return true;
    }

    public static String permissionFor(String name) {
        switch (name) {
            case "اشعارات": case "إشعارات": case "notifications":
                return Build.VERSION.SDK_INT >= 33 ? "android.permission.POST_NOTIFICATIONS" : null;
            case "كاميرا": case "camera": return "android.permission.CAMERA";
            case "موقع": case "location": return "android.permission.ACCESS_FINE_LOCATION";
            case "ميكروفون": case "microphone": return "android.permission.RECORD_AUDIO";
            case "جهات": case "contacts": return "android.permission.READ_CONTACTS";
            case "صور": case "photos":
                return Build.VERSION.SDK_INT >= 33
                        ? "android.permission.READ_MEDIA_IMAGES"
                        : "android.permission.READ_EXTERNAL_STORAGE";
            case "اهتزاز": case "vibration": return "android.permission.VIBRATE";
            case "انترنت": case "internet": return "android.permission.INTERNET";
            default:
                return name.startsWith("android.permission.") ? name : null;
        }
    }

    private static SharedPreferences prefs() {
        return activity.getSharedPreferences("sahl_storage", Context.MODE_PRIVATE);
    }
    public static Object save(Object key, Object val) {
        if (activity != null) prefs().edit().putString(text(key), text(val)).apply();
        return val;
    }
    public static Object load(Object key, Object def) {
        if (activity == null) return def;
        return prefs().getString(text(key), text(def));
    }
    public static Object share(Object text) {
        if (activity == null) return null;
        Intent i = new Intent(Intent.ACTION_SEND);
        i.setType("text/plain");
        i.putExtra(Intent.EXTRA_TEXT, text(text));
        activity.startActivity(Intent.createChooser(i, "مشاركة"));
        return null;
    }
    public static Object openUrl(Object url) {
        if (activity == null) return null;
        activity.startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(text(url))));
        return null;
    }
    public static Object now() { return System.currentTimeMillis(); }
    public static Object date() {
        return new java.text.SimpleDateFormat("yyyy-MM-dd HH:mm",
                java.util.Locale.US).format(new java.util.Date());
    }
    public static Object year() { return (long) java.util.Calendar.getInstance().get(java.util.Calendar.YEAR); }
    public static Object month() { return (long) (java.util.Calendar.getInstance().get(java.util.Calendar.MONTH) + 1); }
    public static Object day() { return (long) java.util.Calendar.getInstance().get(java.util.Calendar.DAY_OF_MONTH); }

    // ---------- standard library: math ----------
    public static Object sqrt(Object v) {
        // موجة 40: نفس دلالة المفسر — سالب/غير رقم خطأ عربي،
        // مش NaN بيتسرب (كان بيعدي في APK ويفشل في المفسر)
        if (!(v instanceof Number)) {
            throw new RuntimeException("«جذر» بتاخد رقم واحد: جذر(9) = 3");
        }
        double x = ((Number) v).doubleValue();
        if (x < 0) {
            throw new RuntimeException(
                    "«جذر» لعدد سالب مالهاش ناتج حقيقي — جذر(-1) مش رقم حقيقي");
        }
        return norm(Math.sqrt(x));
    }

    // موجة 40: مثلثات ولوغاريتمات — رقم حقيقي منتهي بس وناتج
    // منتهي، بنفس رسائل المفسر حرفياً (مفيش NaN/Infinity).
    private static double mathNum(String name, Object v, boolean two) {
        if (!(v instanceof Number)
                || !Double.isFinite(((Number) v).doubleValue())) {
            throw new RuntimeException("«" + name + "» بتاخد "
                    + (two ? "رقمين بس" : "رقم واحد بس"));
        }
        return ((Number) v).doubleValue();
    }
    private static Object mathResult(String name, double r) {
        if (!Double.isFinite(r)) {
            throw new RuntimeException("«" + name
                    + "» الناتج كبير قوي (أكبر من أكبر رقم)");
        }
        return norm(r);
    }
    private static double arcNum(String name, Object v) {
        double x = mathNum(name, v, false);
        if (x < -1 || x > 1) {
            throw new RuntimeException("«" + name
                    + "» بتاخد رقم بين -1 و1 — بره النطاق ده مفيش زاوية حقيقية");
        }
        return x;
    }
    private static double logNum(String name, Object v) {
        double x = mathNum(name, v, false);
        if (x <= 0) {
            throw new RuntimeException("«" + name
                    + "» لعدد صفر أو سالب مالهاش ناتج حقيقي");
        }
        return x;
    }
    public static Object sin(Object v) {
        return mathResult("جيب", Math.sin(mathNum("جيب", v, false)));
    }
    public static Object cos(Object v) {
        return mathResult("جيب_تمام", Math.cos(mathNum("جيب_تمام", v, false)));
    }
    public static Object tan(Object v) {
        return mathResult("ظل", Math.tan(mathNum("ظل", v, false)));
    }
    public static Object asin(Object v) {
        return mathResult("قوس_جيب", Math.asin(arcNum("قوس_جيب", v)));
    }
    public static Object acos(Object v) {
        return mathResult("قوس_جيب_تمام",
                Math.acos(arcNum("قوس_جيب_تمام", v)));
    }
    public static Object atan(Object v) {
        return mathResult("قوس_ظل", Math.atan(mathNum("قوس_ظل", v, false)));
    }
    public static Object atan2(Object y, Object x) {
        return mathResult("قوس_ظل2", Math.atan2(
                mathNum("قوس_ظل2", y, true), mathNum("قوس_ظل2", x, true)));
    }
    public static Object sinh(Object v) {
        return mathResult("جيب_زائدي",
                Math.sinh(mathNum("جيب_زائدي", v, false)));
    }
    public static Object cosh(Object v) {
        return mathResult("جيب_تمام_زائدي",
                Math.cosh(mathNum("جيب_تمام_زائدي", v, false)));
    }
    public static Object tanh(Object v) {
        return mathResult("ظل_زائدي",
                Math.tanh(mathNum("ظل_زائدي", v, false)));
    }
    public static Object log(Object... a) {
        if (a.length < 1 || a.length > 2) {
            throw new RuntimeException("«لوغاريتم» بتاخد رقم أو رقمين");
        }
        double x = logNum("لوغاريتم", a[0]);
        if (a.length == 1) return mathResult("لوغاريتم", Math.log(x));
        double base = mathNum("لوغاريتم", a[1], true);
        if (base <= 0 || base == 1) {
            throw new RuntimeException(
                    "«لوغاريتم» الأساس لازم يكون موجب ومش 1");
        }
        return mathResult("لوغاريتم", Math.log(x) / Math.log(base));
    }
    public static Object log10(Object v) {
        return mathResult("لوغاريتم10", Math.log10(logNum("لوغاريتم10", v)));
    }
    public static Object log2(Object v) {
        return mathResult("لوغاريتم2",
                Math.log(logNum("لوغاريتم2", v)) / Math.log(2));
    }
    public static Object exp(Object v) {
        return mathResult("اسي", Math.exp(mathNum("اسي", v, false)));
    }
    public static Object cbrt(Object v) {
        return mathResult("جذر_تكعيبي",
                Math.cbrt(mathNum("جذر_تكعيبي", v, false)));
    }
    public static Object hypot(Object a, Object b) {
        return mathResult("وتر", Math.hypot(
                mathNum("وتر", a, true), mathNum("وتر", b, true)));
    }
    public static Object toDegrees(Object v) {
        return mathResult("حول_لدرجات",
                Math.toDegrees(mathNum("حول_لدرجات", v, false)));
    }
    public static Object toRadians(Object v) {
        return mathResult("حول_لراديان",
                Math.toRadians(mathNum("حول_لراديان", v, false)));
    }
    public static Object pow(Object a, Object b) {
        if (!(a instanceof Number) || !(b instanceof Number)) {
            throw new RuntimeException("«**» قوة للأرقام بس: 2 ** 3 = 8");
        }
        double base = num(a), exp = num(b);
        if (base == 0 && exp < 0) {
            throw new RuntimeException(
                    "صفر بأس سالب مالوش ناتج (قسمة على صفر)");
        }
        if (base < 0 && exp != Math.floor(exp)) {
            throw new RuntimeException(
                    "«**» لعدد سالب بأس كسري مالهاش ناتج حقيقي");
        }
        double result = Math.pow(base, exp);
        if (Double.isNaN(result)) {
            throw new RuntimeException("«**» مالهاش ناتج حقيقي للقيم دي");
        }
        if (Double.isInfinite(result)) {
            throw new RuntimeException("«**» الناتج كبير قوي (أكبر من أكبر رقم)");
        }
        return norm(result);
    }
    public static Object abs(Object v) { return norm(Math.abs(num(v))); }
    // ارضية/سقف/تقريب لغير المنتهي: المفسر بيرفض بعربي (موجة BP)
    // وJava كانت بترجع inf/nan أو تلجم تقريب(inf) لـ Long.MAX
    // وتقريب(nan) لصفر بصمت (موجة CS)
    private static double finiteNum(Object v, String name) {
        double d = num(v);
        if (!Double.isFinite(d)) {
            throw new RuntimeException(
                    "«" + name + "» بتاخد رقم منتهي، مش لانهاية/مش رقم");
        }
        return d;
    }
    public static Object floor(Object v) {
        return norm(Math.floor(finiteNum(v, "ارضية")));
    }
    public static Object ceil(Object v) {
        return norm(Math.ceil(finiteNum(v, "سقف")));
    }
    public static Object round(Object v) {
        return Math.round(finiteNum(v, "تقريب"));
    }
    public static Object max(Object... a) {
        if (a.length == 0) throw new RuntimeException(
                "الدالة «اكبر» بتاخد قيمة واحدة على الأقل: اكبر(1، 2)");
        double m = num(a[0]); for (Object x : a) m = Math.max(m, num(x)); return norm(m);
    }
    public static Object min(Object... a) {
        if (a.length == 0) throw new RuntimeException(
                "الدالة «اصغر» بتاخد قيمة واحدة على الأقل: اصغر(1، 2)");
        double m = num(a[0]); for (Object x : a) m = Math.min(m, num(x)); return norm(m);
    }
    public static Object random(Object... a) {
        // نفس تحقق المفسر (موجة CS): قبل كده عشوائي(10,5) كان
        // بيرجع قيمة <= 10 بصمت، وعشوائي(0,1e100) بيلف hi-lo+1
        // على long فيطلع سالب ضخم، والقيمة التالتة بتتتجاهل
        if (a.length > 2) throw new RuntimeException(
                "الدالة «عشوائي» بتاخد من 0 لـ 2 قيمة، جالها "
                + a.length);
        if (a.length > 1) {
            double loV = num(a[0]), hiV = num(a[1]);
            if (!Double.isFinite(loV) || !Double.isFinite(hiV)) {
                throw new RuntimeException(
                        "«عشوائي» الحدود لازم تكون أرقام منتهية");
            }
            if (Math.abs(loV) > 9e15 || Math.abs(hiV) > 9e15) {
                throw new RuntimeException(
                        "«عشوائي» الحدود كبيرة قوي (أكبر من 9e15)");
            }
            long lo = (long) loV, hi = (long) hiV;
            if (hi < lo) throw new RuntimeException(
                    "«عشوائي» الحد الأعلى أصغر من الأدنى — "
                    + "عشوائي(1، 6) مش عشوائي(6، 1)");
            return lo + (long) (Math.random() * (hi - lo + 1));
        }
        return Math.random();
    }

    // ---------- standard library: strings ----------
    // مسافات يونيكود زي المفسر (موجة DD): trim/\\s في Java
    // ASCII بس، فـNBSP ومسافة em وNEL كانوا بيفضلوا في APK
    // وبيتشالوا/بيقسموا في المفسر. نفس مجموعة بايثون بالظبط.
    private static boolean isSahlSpace(int cp) {
        return (cp >= 0x09 && cp <= 0x0D) || (cp >= 0x1C && cp <= 0x1F)
                || cp == 0x20 || cp == 0x85 || cp == 0xA0
                || cp == 0x1680 || (cp >= 0x2000 && cp <= 0x200A)
                || cp == 0x2028 || cp == 0x2029 || cp == 0x202F
                || cp == 0x205F || cp == 0x3000;
    }
    private static String trimUnicode(String s) {
        int start = 0, end = s.length();
        while (start < end) {
            int cp = s.codePointAt(start);
            if (!isSahlSpace(cp)) break;
            start += Character.charCount(cp);
        }
        while (end > start) {
            int cp = s.codePointBefore(end);
            if (!isSahlSpace(cp)) break;
            end -= Character.charCount(cp);
        }
        return s.substring(start, end);
    }
    public static Object split(Object s, Object... sep) {
        List<Object> r = new ArrayList<>();
        if (sep.length == 0) {
            // من غير فاصل: تقسيم على أي مسافات يونيكود زي
            // المفسر، والفاضي قائمة فاضية
            String str = text(s);
            int i = 0;
            while (i < str.length()) {
                while (i < str.length()
                        && isSahlSpace(str.codePointAt(i))) {
                    i += Character.charCount(str.codePointAt(i));
                }
                if (i >= str.length()) break;
                int start = i;
                while (i < str.length()
                        && !isSahlSpace(str.codePointAt(i))) {
                    i += Character.charCount(str.codePointAt(i));
                }
                r.add(str.substring(start, i));
            }
            return r;
        }
        String separator = text(sep[0]);
        if (separator.isEmpty()) {
            throw new RuntimeException("«قسم» الفاصل ماينفعش يكون نص فاضي — "
                    + "قسم(نص) من غير فاصل بتقسم على المسافات");
        }
        // حد -1: الفاصل في الآخر بيخلي عنصر فاضي أخير زي المفسر،
        // مش بيتدفن بصمت زي split الافتراضية في Java
        for (String p : text(s).split(
                java.util.regex.Pattern.quote(separator), -1)) {
            r.add(p);
        }
        return r;
    }
    public static Object join(Object list, Object... sep) {
        StringBuilder sb = new StringBuilder();
        if (!(list instanceof List)) {
            throw new RuntimeException("الدالة «وصل» بتاخد قائمة "
                    + "أول قيمة: وصل([\"أ\"، \"ب\"]، \"-\")");
        }
        List<?> l = (List<?>) list;
        String s = sep.length > 0 ? text(sep[0]) : "";
        for (int i = 0; i < l.size(); i++) {
            String part = text(l.get(i));
            // سقف وصل 10 مليون زي المفسر (موجة CH)
            if ((long) sb.length() + (i > 0 ? s.length() : 0)
                    + part.length() > 10000000L) {
                throw new RuntimeException(
                        "النص الناتج كبير قوي (أكتر من 10 مليون حرف)");
            }
            if (i > 0) sb.append(s);
            sb.append(part);
        }
        return sb.toString();
    }
    public static Object upper(Object s) {
        // ROOT مش لغة الجهاز: i في تركي كانت İ (موجة DD)
        return caseText(text(s), true);
    }
    public static Object lower(Object s) {
        return caseText(text(s), false);
    }
    private static String caseText(String s, boolean upper) {
        // توسع ß->SS/İ->i̇ بيعدي سقف 10 مليون زي المفسر (موجة DL)،
        // وString.toUpperCase على نص كله ß تربيعي في Java
        // (6 مليون حرف ماخلصتش في دقيقة) فالتحويل هنا لكل نقطة
        // ترميز: العادي بـCharacter والموسّع بس بتحويل نصي مفرد،
        // والسقف بيتحقق أثناء التجميع قبل ما الناتج يكبر.
        if (s.length() > 10000000) {
            throw new RuntimeException(
                    "النص الناتج كبير قوي (أكتر من 10 مليون حرف)");
        }
        StringBuilder out = new StringBuilder(s.length());
        for (int i = 0; i < s.length();) {
            int cp = s.codePointAt(i);
            int w = Character.charCount(cp);
            if (!upper && cp == 0x03A3) {
                out.append(finalSigma(s, i) ? '\u03C2' : '\u03C3');
            } else if (expandsCase(cp, upper)) {
                String one = new String(Character.toChars(cp));
                out.append(upper
                        ? one.toUpperCase(java.util.Locale.ROOT)
                        : one.toLowerCase(java.util.Locale.ROOT));
            } else {
                out.appendCodePoint(upper
                        ? Character.toUpperCase(cp)
                        : Character.toLowerCase(cp));
            }
            if (out.length() > 10000000) {
                throw new RuntimeException(
                        "النص الناتج كبير قوي (أكتر من 10 مليون حرف)");
            }
            i += w;
        }
        return out.toString();
    }
    private static boolean expandsCase(int cp, boolean upper) {
        if (!upper) return cp == 0x0130;
        return cp == 0x00DF || cp == 0x0149 || cp == 0x01F0
                || cp == 0x0390 || cp == 0x03B0 || cp == 0x0587
                || (cp >= 0x1E96 && cp <= 0x1E9A)
                || (cp >= 0x1F80 && cp <= 0x1FAF)
                || cp == 0x1FBC || cp == 0x1FCC || cp == 0x1FFC
                || (cp >= 0xFB00 && cp <= 0xFB06)
                || (cp >= 0xFB13 && cp <= 0xFB17);
    }
    private static boolean finalSigma(String s, int at) {
        // ς في آخر الكلمة اليونانية زي بايثون/Java الكلي
        boolean before = false;
        for (int j = at; j > 0;) {
            int cp = s.codePointBefore(j);
            j -= Character.charCount(cp);
            if (caseIgnorable(cp)) continue;
            before = Character.isLetter(cp);
            break;
        }
        if (!before) return false;
        for (int j = at + 1; j < s.length();) {
            int cp = s.codePointAt(j);
            j += Character.charCount(cp);
            if (caseIgnorable(cp)) continue;
            return !Character.isLetter(cp);
        }
        return true;
    }
    private static boolean caseIgnorable(int cp) {
        int t = Character.getType(cp);
        return t == Character.NON_SPACING_MARK
                || t == Character.ENCLOSING_MARK
                || t == Character.FORMAT
                || t == Character.MODIFIER_LETTER
                || t == Character.MODIFIER_SYMBOL
                || cp == 0x0027 || cp == 0x2019;
    }
    public static Object trim(Object s) { return trimUnicode(text(s)); }
    public static Object containsText(Object s, Object part) { return text(s).contains(text(part)); }
    public static Object replace(Object s, Object from, Object to) {
        String str = text(s), old = text(from), neu = text(to);
        // سقف استبدل 10 مليون قبل التخصيص زي المفسر (موجة CH)
        long hits = 0;
        if (old.isEmpty()) {
            hits = (long) str.length() + 1;
        } else {
            int at = 0;
            while ((at = str.indexOf(old, at)) >= 0) {
                hits++;
                at += old.length();
            }
        }
        if (str.length() + hits * (neu.length() - old.length())
                > 10000000L) {
            throw new RuntimeException(
                    "النص الناتج كبير قوي (أكتر من 10 مليون حرف)");
        }
        return str.replace(old, neu);
    }
    public static Object startsWith(Object s, Object p) { return text(s).startsWith(text(p)); }
    public static Object endsWith(Object s, Object p) { return text(s).endsWith(text(p)); }

    // ---------- standard library: lists ----------
    // عناصر قائمة أو حروف نص بنقاط الترميز زي المفسر
    // (موجة DD): رتب("جأب")/اول("أب") كانوا ClassCastException
    // إنجليزي خام في APK، وقيمة غير قائمة/نص خطأ عربي.
    private static List<Object> listItems(String name, Object v) {
        if (v instanceof List) return new ArrayList<>((List<?>) v);
        if (v instanceof String) {
            List<Object> r = new ArrayList<>();
            ((String) v).codePoints().forEach(cp ->
                    r.add(new String(Character.toChars(cp))));
            return r;
        }
        throw new RuntimeException("الدالة «" + name
                + "» بتاخد قائمة، جالها «" + typeOf(v) + "»");
    }
    public static Object sort(Object list) {
        List<Object> r = listItems("رتب", list);
        r.sort((a, b) -> cmp(a, b));
        return r;
    }
    public static Object reverse(Object list) {
        List<Object> r = listItems("اعكس", list);
        java.util.Collections.reverse(r);
        return r;
    }
    // مجموع/متوسط صارم زي المفسر (موجة DD): num() كان بيحول
    // "5" لرقم بصمت في APK والمفسر بيرفض؛ المنطقي بيتحسب
    // 1/0 زي باقي الحساب والمفسر المدمج.
    private static double sumStrict(String name, List<Object> items) {
        double s = 0;
        for (Object x : items) {
            if (!(x instanceof Number) && !(x instanceof Boolean)) {
                throw new RuntimeException(
                        "«" + name + "» بيجمع أرقام بس");
            }
            s += num(x);
        }
        return s;
    }
    public static Object sum(Object list) {
        return norm(sumStrict("مجموع", listItems("مجموع", list)));
    }
    public static Object avg(Object list) {
        List<Object> l = listItems("متوسط", list);
        return l.isEmpty() ? 0L
                : norm(sumStrict("متوسط", l) / l.size());
    }
    public static Object first(Object list) {
        List<Object> l = listItems("اول", list);
        return l.isEmpty() ? null : l.get(0);
    }
    public static Object last(Object list) {
        List<Object> l = listItems("اخر", list);
        return l.isEmpty() ? null : l.get(l.size() - 1);
    }
    public static Object removeValue(Object list, Object val) {
        List<Object> r = new ArrayList<>();
        for (Object x : (List<?>) list) if (!eq(x, val)) r.add(x);
        return r;
    }
    public static Object containsItem(Object list, Object val) {
        if (list instanceof AsyncGenerator) {
            throw new RuntimeException(
                "«في» مابتشتغلش على مولد غير متزامن — استخدم "
                + "انتظر م.يوجد(دالة(س) { رجع س == قيمة }) أو كرر في");
        }
        if (list instanceof Generator) {
            Generator gen = (Generator) list;
            while (true) {
                Generator.Step step = gen.resume("next", null);
                if (step.done) return false;
                if (eq(step.value, val)) return true;
            }
        }
        if (list instanceof java.util.Set) return setContains(list, val);
        for (Object x : (List<?>) list) if (eq(x, val)) return true;
        return false;
    }


    // ---------- مكتبة تصميم هادئة (0.6) ----------
    /** مسافة_تصميم(1..6): سلم مسافات 4/8/12/16/24/32. */
    public static Object designSpace(Object step) {
        int[] scale = {4, 8, 12, 16, 24, 32};
        int i = Math.max(1, Math.min(6, (int) num(step)));
        return (long) scale[i - 1];
    }
    /** حجم_خط("صغير"|"عادي"|"عنوان"|"كبير"): سلم خط صغير أنيق. */
    public static Object designFontSize(Object kind) {
        String k = text(kind);
        if (k.equals("صغير") || k.equals("caption")) return 12L;
        if (k.equals("عنوان") || k.equals("title")) return 18L;
        if (k.equals("كبير") || k.equals("display")) return 23L;
        return 15L;
    }
    /** لون_هادي("خلفية"|"سطح"|"نص"|"أساسي", داكن؟) */
    public static Object calmColor(Object... a) {
        String k = a.length > 0 ? text(a[0]) : "أساسي";
        boolean dark = a.length > 1 && truthy(a[1]);
        if (k.equals("خلفية") || k.equals("background")) return dark ? "#101010" : "#FBFBF9";
        if (k.equals("سطح") || k.equals("surface")) return dark ? "#1A1A19" : "#FFFFFF";
        if (k.equals("نص") || k.equals("text")) return dark ? "#F2F2EF" : "#1B1B19";
        if (k.equals("خافت") || k.equals("dim")) return dark ? "#A6A6A0" : "#6F6F6A";
        return dark ? "#8FC7B0" : "#256B57";
    }
    // ---------- مكتبة محادثة (0.6) ----------
    /** عنوان_محادثة(نص): عنوان قصير من أول رسالة. */
    public static Object chatTitle(Object textValue) {
        String s = text(textValue).trim().replaceAll("\\s+", " ");
        return s.length() <= 42 ? s : s.substring(0, 42).trim() + "…";
    }
    /** كلمات_مفتاحية(نص): أهم كلمات الرسالة من غير كلمات الوقف. */
    public static Object keywords(Object textValue) {
        java.util.LinkedHashSet<Object> out = new java.util.LinkedHashSet<>();
        java.util.Set<String> stop = new java.util.HashSet<>(java.util.Arrays.asList(
            "في","من","إلى","على","أن","ما","هو","هي","أنا","انت","عايز","عاوز","لو","مع","ده","دي"));
        for (String w : text(textValue).replaceAll("[^\\p{L}\\p{N} ]", " ").split("\\s+")) {
            if (w.length() > 2 && !stop.contains(w)) out.add(w);
            if (out.size() >= 6) break;
        }
        return new ArrayList<>(out);
    }

    // ---------- functions as values + async ----------
    // ---------- مولدات كسولة (موجة 31) ----------
    /** حقن اقفل() عند ولد: اخيرا بتشتغل وامسك مابيمسكهاش. */
    public static final class GeneratorClose extends RuntimeException {
        public GeneratorClose() { super("المولد اتقفل"); }
    }
    /** حقن ارمي_في(قيمة) عند ولد: امسك بيمسكها بالقيمة بنوعها. */
    public static final class GeneratorThrow extends RuntimeException {
        public final Object value;
        public GeneratorThrow(Object value) {
            super(text(value));
            this.value = value;
        }
    }
    private static final class GeneratorAbort extends RuntimeException {
        GeneratorAbort() { super("المولد وقف"); }
    }

    /**
     * مولد كسول حقيقي: جسم الدالة بيشتغل على خيط خاص بيه، وبيقف
     * عند كل ولد لحد ما المستهلك يسحب تاني. النداء نفسه مايشغلش
     * الجسم ولا حتى الخيط — الخيط بيبدأ مع أول سحبة. مولد لا
     * نهائي آمن طالما المستهلك بيقف (خد/اول/اقطع/اقفل).
     */
    public static final class Generator {
        public final String name;
        /** مولد غير متزامن (موجة 34): خطواته عبر AsyncGenerator. */
        public final boolean async;
        private final SahlFn body;
        private final Object lock = new Object();
        private String state = "new";  // new|suspended|running|finished
        private Object requestKind;
        private Object requestValue;
        private Object outcomeKind;    // yield|return|error
        private Object outcomeValue;
        private boolean closing;
        /** إغلاق مطلوب وهو شغال: يتحقن عند انتظر/نام/ولد. */
        private volatile boolean closeRequested;
        private Object returnValue;
        private Thread thread;

        public Generator(String name, SahlFn body) {
            this(name, body, false);
        }

        public Generator(String name, SahlFn body, boolean async) {
            this.name = name == null ? "مولد" : name;
            this.body = body;
            this.async = async;
        }

        public void requestClose() { closeRequested = true; }
        public boolean closeRequested() { return closeRequested; }

        public boolean finished() {
            synchronized (lock) { return state.equals("finished"); }
        }
        public boolean started() {
            synchronized (lock) { return !state.equals("new"); }
        }
        public String state() {
            synchronized (lock) { return state; }
        }
        public Object returnValue() {
            synchronized (lock) { return returnValue; }
        }
        @Override public String toString() {
            return async ? "<مولد غير متزامن " + name + ">"
                    : "<مولد " + name + ">";
        }

        private void runBody() {
            CURRENT.set(this);
            Object result = null;
            RuntimeException error = null;
            try {
                result = body.call();
            } catch (GeneratorClose close) {
                result = null;
            } catch (GeneratorAbort abort) {
                return;  // الخطأ اتبعت خلاص من yieldValue
            } catch (RuntimeException e) {
                error = e;
            } finally {
                CURRENT.remove();
            }
            synchronized (lock) {
                returnValue = result;
                state = "finished";
                outcomeKind = error == null ? "return" : "error";
                outcomeValue = error == null ? result : error;
                lock.notifyAll();
            }
        }

        /** من خيط الجسم عند ولد: ابعت القيمة واقف لحد الطلب الجاي. */
        Object yieldValue(Object value) {
            Generator gen = CURRENT.get();
            if (gen != this) {
                throw new RuntimeException(
                    "«ولد» بره دالة مولدة شغالة");
            }
            synchronized (lock) {
                if (closeRequested && !closing) {
                    // إغلاق مطلوب وهو شغال (إلغاء خطوة): الولد
                    // مايتنشرش والإغلاق يتحقن هنا
                    closing = true;
                    throw new GeneratorClose();
                }
                if (closing) {
                    state = "finished";
                    outcomeKind = "error";
                    outcomeValue = new RuntimeException(
                        "المولد «" + name + "» حاول يولد وهو بيتقفل — "
                        + "اخيرا للتنضيف بس، مش لتوليد قيم جديدة");
                    lock.notifyAll();
                    throw new GeneratorAbort();
                }
                state = "suspended";
                outcomeKind = "yield";
                outcomeValue = value;
                lock.notifyAll();
                while (requestKind == null) {
                    try {
                        lock.wait();
                    } catch (InterruptedException e) {
                        Thread.currentThread().interrupt();
                        throw new RuntimeException(
                            "المولد «" + name + "» اتقاطع وهو واقف");
                    }
                }
                String kind = (String) requestKind;
                Object payload = requestValue;
                requestKind = null;
                requestValue = null;
                state = "running";
                if (kind.equals("close")) {
                    closing = true;
                    throw new GeneratorClose();
                }
                if (kind.equals("throw")) {
                    throw new GeneratorThrow(payload);
                }
                return payload;
            }
        }

        /** نتيجة سحبة: {done, value}. */
        public static final class Step {
            public final boolean done;
            public final Object value;
            Step(boolean done, Object value) {
                this.done = done;
                this.value = value;
            }
        }

        public Step resume(String kind, Object payload) {
            synchronized (lock) {
                if (state.equals("finished")) {
                    if (kind.equals("close")) {
                        return new Step(true, returnValue);
                    }
                    if (kind.equals("throw")) {
                        throw new SahlThrow(payload);
                    }
                    return new Step(true, returnValue);
                }
                if (state.equals("running")) {
                    throw new RuntimeException(
                        "المولد «" + name + "» شغال دلوقتي — ماينفعش "
                        + "تسحب منه وهو بيولد (دخول متداخل)");
                }
                if (state.equals("new")) {
                    if (kind.equals("close")) {
                        state = "finished";
                        return new Step(true, null);
                    }
                    if (kind.equals("throw")) {
                        state = "finished";
                        throw new SahlThrow(payload);
                    }
                    if (kind.equals("send") && payload != null) {
                        throw new RuntimeException(
                            "ماينفعش تبعت قيمة لمولد لسه مابدأش — "
                            + "اسحب أول قيمة بـ التالي() وبعدين ارسل");
                    }
                    state = "running";
                    thread = new Thread(this::runBody,
                                        "sahl-generator-" + name);
                    thread.setDaemon(true);
                    thread.start();
                } else {  // suspended
                    state = "running";
                    requestKind = kind;
                    requestValue = payload;
                    lock.notifyAll();
                }
                while (outcomeKind == null) {
                    try {
                        lock.wait();
                    } catch (InterruptedException e) {
                        Thread.currentThread().interrupt();
                        throw new RuntimeException(
                            "السحب من المولد «" + name + "» اتقاطع");
                    }
                }
                String outcome = (String) outcomeKind;
                Object value = outcomeValue;
                outcomeKind = null;
                outcomeValue = null;
                if (outcome.equals("yield")) {
                    return new Step(false, value);
                }
                if (outcome.equals("return")) {
                    return new Step(true, value);
                }
                RuntimeException error = (RuntimeException) value;
                if (error instanceof GeneratorThrow) {
                    throw new SahlThrow(((GeneratorThrow) error).value);
                }
                throw error;
            }
        }

        public Object nextValue(Object[] args) {
            if (args.length > 1) {
                throw new RuntimeException(
                    "«التالي» بتاخد بديل اختياري واحد بس");
            }
            Step step = resume("next", null);
            if (!step.done) return step.value;
            if (args.length == 1) return args[0];
            throw new RuntimeException(
                "المولد «" + name + "» خلص، مفيش قيمة تالية — "
                + "استخدم التالي(بديل) أو خطوة()");
        }
        public Object sendValue(Object[] args) {
            if (args.length < 1 || args.length > 2) {
                throw new RuntimeException(
                    "«ارسل» بتاخد قيمة وبديل اختياري");
            }
            Step step = resume("send", args[0]);
            if (!step.done) return step.value;
            if (args.length == 2) return args[1];
            throw new RuntimeException(
                "المولد «" + name + "» خلص، مفيش قيمة تالية — "
                + "استخدم ارسل(قيمة، بديل) أو خطوة()");
        }
        public Object throwValue(Object payload) {
            Step step = resume("throw", payload);
            if (!step.done) return step.value;
            throw new SahlThrow(payload);
        }
        public Object close() {
            return resume("close", null).value;
        }
        public Map<Object, Object> stepMap() {
            Step step = resume("next", null);
            Map<Object, Object> out = new LinkedHashMap<>();
            out.put("قيمة", step.value);
            out.put("خلص", step.done);
            out.put("منتهي", step.done);
            out.put("value", step.value);
            out.put("done", step.done);
            return out;
        }
        public List<Object> drain() {
            List<Object> out = new ArrayList<>();
            while (true) {
                Step step = resume("next", null);
                if (step.done) return out;
                // مولد لا نهائي كان بيملأ الذاكرة بلا حد (موجة DL)
                if (out.size() >= 10000000) {
                    throw new RuntimeException(
                            "القائمة الناتجة كبيرة قوي "
                            + "(أكتر من 10 مليون عنصر)");
                }
                out.add(step.value);
            }
        }
    }

    /**
     * مولد غير متزامن (موجة 34): غير_متزامن دالة فيها ولد.
     * النداء كسول (الجسم وخيطه مايبدأوش غير مع أول خطوة)، وكل
     * خطوة بترجع CompletableFuture يتنتظر بـ انتظر. الخطوات
     * بتتسلسل FIFO على منفذ أحادي الخيط. إلغاء خطوة شغالة
     * بيطلب إغلاق المولد عند أول انتظر/نام/ولد فـ اخيرا تشتغل؛
     * إلغاء خطوة في الطابور بيلغيها من غير ما يلمس المولد.
     */
    public static final class AsyncGenerator {
        public final Generator core;
        private final java.util.concurrent.ExecutorService steps;
        private final Object stepLock = new Object();

        public AsyncGenerator(String name, SahlFn body) {
            this(new Generator(name, body, true));
        }

        public AsyncGenerator(Generator core) {
            this.core = core;
            this.steps = java.util.concurrent.Executors
                    .newSingleThreadExecutor(runnable -> {
                        Thread thread = new Thread(runnable,
                                "sahl-async-generator-" + core.name);
                        thread.setDaemon(true);
                        return thread;
                    });
        }

        public String name() { return core.name; }
        public boolean finished() { return core.finished(); }
        public boolean started() { return core.started(); }
        public String state() { return core.state(); }
        public Object returnValue() { return core.returnValue(); }
        @Override public String toString() { return core.toString(); }

        /** مستقبل خطوة: إلغاؤه وهو شغال بيقفل المولد. */
        public final class StepFuture
                extends java.util.concurrent
                        .CompletableFuture<Object> {
            private boolean startedStep;

            synchronized boolean markStarted() {
                if (isCancelled()) return false;
                startedStep = true;
                return true;
            }

            @Override
            public boolean cancel(boolean mayInterruptIfRunning) {
                boolean wasStarted;
                synchronized (this) { wasStarted = startedStep; }
                boolean cancelled = super.cancel(false);
                if (cancelled && wasStarted) core.requestClose();
                return cancelled;
            }
        }

        /** يشغل شغل خطوة في الطابور ويرجع مستقبله. */
        public java.util.concurrent.CompletableFuture<Object>
                submit(SahlFn work) {
            StepFuture future = new StepFuture();
            steps.execute(() -> {
                if (!future.markStarted()) return;
                // قفل الخطوات طول الشغل: خطوة يدوية ومشتق/تفويض
                // مايسحبوش في نفس اللحظة. الشغل نفسه يستخدم
                // core.resume مباشرة مش resumeLocked (القفل معاه).
                synchronized (stepLock) {
                    try {
                        future.complete(work.call());
                    } catch (Throwable error) {
                        future.completeExceptionally(error);
                    }
                }
            });
            return future;
        }

        /** خطوة متزامنة تحت قفل الخطوات (تفويض/مشتق/كرر في). */
        public Generator.Step resumeLocked(String kind,
                                           Object payload) {
            synchronized (stepLock) {
                return core.resume(kind, payload);
            }
        }

        public Object closeLocked() {
            synchronized (stepLock) {
                return core.close();
            }
        }

        public java.util.concurrent.CompletableFuture<Object>
                nextValue(Object[] args) {
            return submit(a -> core.nextValue(args));
        }

        public java.util.concurrent.CompletableFuture<Object>
                stepMap() {
            return submit(a -> core.stepMap());
        }

        public java.util.concurrent.CompletableFuture<Object>
                sendValue(Object[] args) {
            return submit(a -> core.sendValue(args));
        }

        public java.util.concurrent.CompletableFuture<Object>
                throwValue(Object payload) {
            return submit(a -> core.throwValue(payload));
        }

        public java.util.concurrent.CompletableFuture<Object>
                closeAsync() {
            return submit(a -> core.close());
        }

        public java.util.concurrent.CompletableFuture<Object>
                drainAsync() {
            return submit(a -> core.drain());
        }

        /** مولد غير متزامن مشتق كسول: قفله بيقفل المصدر. */
        public AsyncGenerator derived(String name, SahlFn transform) {
            return new AsyncGenerator(new Generator(name, args -> {
                try {
                    return transform.call();
                } finally {
                    closeLocked();
                }
            }, true));
        }

        public AsyncGenerator takeDrop(String name, Object countArg,
                                       boolean take) {
            if (!(countArg instanceof Number)
                    || countArg instanceof Boolean) {
                throw new RuntimeException(
                    "«" + name + "» بتاخد عدد صحيح صفر أو أكتر");
            }
            double d = ((Number) countArg).doubleValue();
            if (d < 0 || d != Math.floor(d)) {
                throw new RuntimeException(
                    "«" + name + "» بتاخد عدد صحيح صفر أو أكتر");
            }
            long n = (long) d;
            return derived(name + "(" + core.name + ")", args -> {
                long skipped = 0, taken = 0;
                while (true) {
                    if (take && taken >= n) return null;
                    Generator.Step step =
                            resumeLocked("next", null);
                    if (step.done) return null;
                    if (!take && skipped < n) {
                        skipped++;
                        continue;
                    }
                    taken++;
                    yieldValue(step.value);
                }
            });
        }
    }

    /** خصائص المولد غير المتزامن بالاسم (زي generatorProperty). */
    public static Object asyncGeneratorProperty(
            AsyncGenerator gen, String name) {
        switch (name) {
            case "منتهي": case "منتهية": case "خلص":
            case "done": case "finished":
                return gen.finished();
            case "بدأ": case "بدا": case "started":
                return gen.started();
            case "نتيجة": case "result":
                return gen.returnValue();
            case "اسم": case "name":
                return gen.name();
            case "حالة": case "state":
                switch (gen.state()) {
                    case "new": return "جديد";
                    case "suspended": return "واقف";
                    case "running": return "شغال";
                    default: return "خلص";
                }
            default:
                throw new RuntimeException(
                    "المولد غير المتزامن مفيهوش «" + name + "»");
        }
    }

    private static final ThreadLocal<Generator> CURRENT =
            new ThreadLocal<>();

    public static Generator currentGenerator() { return CURRENT.get(); }

    public static Object yieldValue(Object value) {
        Generator gen = CURRENT.get();
        if (gen == null) {
            throw new RuntimeException(
                "«ولد» لازم تكون جوه دالة مولدة شغالة");
        }
        return gen.yieldValue(value);
    }

    /** مولد مشتق كسول (حول/صفي/فريدة/خد/اسقط): قفله بيقفل المصدر. */
    public static Generator derivedGenerator(
            String name, Generator source, SahlFn transform) {
        return new Generator(name, args -> {
            try {
                return transform.call();
            } finally {
                source.close();
            }
        });
    }

    public static Generator generatorTakeDrop(
            Generator source, String name, Object countArg,
            boolean take) {
        if (!(countArg instanceof Number)
                || countArg instanceof Boolean) {
            throw new RuntimeException(
                "«" + name + "» بتاخد عدد صحيح صفر أو أكتر");
        }
        double d = ((Number) countArg).doubleValue();
        if (d < 0 || d != Math.floor(d)) {
            throw new RuntimeException(
                "«" + name + "» بتاخد عدد صحيح صفر أو أكتر");
        }
        long n = (long) d;
        return derivedGenerator(name + "(" + source.name + ")", source,
                args -> {
                    long skipped = 0, taken = 0;
                    while (true) {
                        if (take && taken >= n) return null;
                        Generator.Step step =
                                source.resume("next", null);
                        if (step.done) return null;
                        if (!take && skipped < n) {
                            skipped++;
                            continue;
                        }
                        taken++;
                        yieldValue(step.value);
                    }
                });
    }

    /** طرق المولد اللي مش محتاجة مساعدات MainActivity. */
    public static Object generatorMethod(
            Generator gen, String name, Object... args) {
        switch (name) {
            case "التالي": case "next":
                return gen.nextValue(args);
            case "خطوة": case "step":
                if (args.length != 0) {
                    throw new RuntimeException(
                        "«خطوة» مابتاخدش معاملات");
                }
                return gen.stepMap();
            case "ارسل": case "أرسل": case "ابعت": case "send":
                return gen.sendValue(args);
            case "ارمي_في": case "ارمي": case "throw":
                if (args.length != 1) {
                    throw new RuntimeException(
                        "«ارمي_في» بتاخد قيمة واحدة");
                }
                return gen.throwValue(args[0]);
            case "اقفل": case "اغلق": case "أغلق": case "close":
                if (args.length != 0) {
                    throw new RuntimeException(
                        "«اقفل» مابتاخدش معاملات");
                }
                return gen.close();
            case "الى_قائمة": case "اجمع_قائمة": case "قائمة":
            case "to_list": case "toList":
                if (args.length != 0) {
                    throw new RuntimeException(
                        "«الى_قائمة» مابتاخدش معاملات");
                }
                return gen.drain();
            case "اجمع": case "collect": {
                if (args.length != 1) {
                    throw new RuntimeException(
                        "«اجمع» بتاخد دالة واحدة");
                }
                long count = 0;
                while (true) {
                    Generator.Step step = gen.resume("next", null);
                    if (step.done) return count;
                    count++;
                    callFn(args[0], step.value);
                }
            }
            case "خد": case "خذ": case "take":
                if (args.length != 1) {
                    throw new RuntimeException(
                        "«خد» بتاخد عدد واحد");
                }
                return generatorTakeDrop(gen, "خد", args[0], true);
            case "اسقط": case "تخطى": case "drop":
                if (args.length != 1) {
                    throw new RuntimeException(
                        "«اسقط» بتاخد عدد واحد");
                }
                return generatorTakeDrop(gen, "اسقط", args[0], false);
            case "طول": case "length": case "size":
                throw new RuntimeException(
                    "المولد الكسول طوله مش معروف قبل ما يخلص — "
                    + "اسحب بـ التالي/خطوة أو حوله قائمة بـ قائمة(م) "
                    + "لو متأكد إنه بيخلص");
            default:
                throw new RuntimeException(
                    "المولد مفيهوش «" + name + "» — جرّب التالي/خطوة/"
                    + "ارسل/ارمي_في/اقفل/الى_قائمة/حول/صفي/خد/اسقط");
        }
    }

    public static Object generatorProperty(Generator gen, String name) {
        switch (name) {
            case "منتهي": case "منتهية": case "خلص":
            case "done": case "finished":
                return gen.finished();
            case "بدأ": case "بدا": case "started":
                return gen.started();
            case "نتيجة": case "result":
                return gen.returnValue();
            case "اسم": case "name":
                return gen.name;
            case "حالة": case "state":
                switch (gen.state()) {
                    case "new": return "جديد";
                    case "suspended": return "واقف";
                    case "running": return "شغال";
                    default: return "خلص";
                }
            default:
                throw new RuntimeException(
                    "المولد مفيهوش «" + name + "»");
        }
    }

    public interface SahlFn { Object call(Object... args); }

    public static Object callFn(Object fn, Object... args) {
        if (fn instanceof SahlFn) return ((SahlFn) fn).call(args);
        throw new RuntimeException("ده مش دالة عشان تتنادى");
    }
    /** بعد(ثواني، دالة): run later on the UI thread without freezing the app. */
    public static Object after(Object seconds, final Object fn) {
        // موجة EG: نفس تحقق المفسر — سالب/لانهائي/مش دالة كانوا
        // بيعدوا بصمت أو يفيضوا في التحويل لـ long
        if (!(seconds instanceof Number)
                || !Double.isFinite(((Number) seconds).doubleValue())
                || ((Number) seconds).doubleValue() < 0
                || ((Number) seconds).doubleValue() > 86400) {
            throw new RuntimeException(
                    "«بعد» بتاخد ثواني (رقم صفر أو أكتر، لحد يوم "
                    + "واحد 86400) ودالة");
        }
        if (!(fn instanceof SahlFn)) {
            throw new RuntimeException(
                    "«بعد» بتاخد دالة تنفذها بعدين: "
                    + "بعد(2، دالة() { ... })");
        }
        long ms = (long) (num(seconds) * 1000);
        new android.os.Handler(android.os.Looper.getMainLooper())
                .postDelayed(() -> {
                    try { callFn(fn); }
                    catch (Throwable e) { print("خطأ: " + e.getMessage()); }
                }, ms);
        return null;
    }
    /** خلفية(دالة): run on a background thread. */
    public static Object background(final Object fn) {
        if (!(fn instanceof SahlFn)) {
            throw new RuntimeException(
                    "«خلفية» بتاخد دالة: خلفية(دالة() { ... })");
        }
        new Thread(() -> {
            try { callFn(fn); }
            catch (Throwable e) { print("خطأ: " + e.getMessage()); }
        }).start();
        return null;
    }
    /** Optional type hint check: متغير س: رقم = 5 */
    public static Object checkType(Object value, Object typeName) {
        String want = text(typeName);
        String got = text(typeOf(value));
        boolean ok = want.equals(got)
                || (want.equals("قائمة") && value instanceof List)
                || (want.equals("قاموس") && value instanceof Map)
                || (want.equals("طقم") && value instanceof java.util.Set)
                || (want.equals("set") && value instanceof java.util.Set)
                || want.equals("اي") || want.equals("أي");
        if (!ok) throw new RuntimeException(
                "النوع غلط: كنت مستني «" + want + "» بس جالي «" + got + "»");
        return value;
    }

    // ---------- تكاملات: شبكة/طقس/حساسات/قاعدة بيانات ----------
    private static void deliver(final Object fn, final Object value) {
        if (fn == null) return;
        new android.os.Handler(android.os.Looper.getMainLooper()).post(() -> {
            try { callFn(fn, value); }
            catch (Throwable e) { print("خطأ: " + e.getMessage()); }
        });
    }

    private static String httpGet(String url) throws Exception {
        SahlSecure.requireHttps(url); // cleartext مقفول (عدا localhost)
        java.net.HttpURLConnection conn =
                (java.net.HttpURLConnection) new java.net.URL(url).openConnection();
        conn.setConnectTimeout(10000);
        conn.setReadTimeout(15000);
        conn.setRequestProperty("User-Agent", "Sahl/0.4");
        SahlSecure.applyPinning(conn); // تثبيت شهادة من sahl.json
        java.io.InputStream in = conn.getInputStream();
        java.io.ByteArrayOutputStream out = new java.io.ByteArrayOutputStream();
        byte[] buf = new byte[8192];
        int n;
        while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
        in.close();
        return out.toString("UTF-8");
    }

    /** اجلب_رابط(رابط، دالة): GET في الخلفية، الدالة تستلم النص. */
    public static Object fetchUrl(final Object url, final Object fn) {
        new Thread(() -> {
            try { deliver(fn, httpGet(text(url))); }
            catch (Throwable e) { deliver(fn, "خطأ: " + e.getMessage()); }
        }).start();
        return null;
    }

    /** طقس(مدينة، دالة): طقس حالي من wttr.in من غير مفتاح API. */
    public static Object weather(final Object city, final Object fn) {
        new Thread(() -> {
            try {
                String q = java.net.URLEncoder.encode(text(city), "UTF-8");
                deliver(fn, httpGet("https://wttr.in/" + q + "?format=3").trim());
            } catch (Throwable e) { deliver(fn, "خطأ: " + e.getMessage()); }
        }).start();
        return null;
    }

    /** حساسات("تسارع"/"جيروسكوب"/"ضوء"، دالة): قراءة واحدة من الحساس. */
    public static Object sensor(final Object name, final Object fn) {
        if (activity == null) return null;
        String n = text(name);
        int type = android.hardware.Sensor.TYPE_ACCELEROMETER;
        if (n.equals("جيروسكوب") || n.equals("gyroscope"))
            type = android.hardware.Sensor.TYPE_GYROSCOPE;
        else if (n.equals("ضوء") || n.equals("light"))
            type = android.hardware.Sensor.TYPE_LIGHT;
        else if (n.equals("قرب") || n.equals("proximity"))
            type = android.hardware.Sensor.TYPE_PROXIMITY;
        final android.hardware.SensorManager sm = (android.hardware.SensorManager)
                activity.getSystemService(android.content.Context.SENSOR_SERVICE);
        android.hardware.Sensor s = sm == null ? null : sm.getDefaultSensor(type);
        if (s == null) { deliver(fn, "الحساس مش موجود"); return null; }
        final android.hardware.SensorEventListener[] holder =
                new android.hardware.SensorEventListener[1];
        holder[0] = new android.hardware.SensorEventListener() {
            public void onSensorChanged(android.hardware.SensorEvent e) {
                sm.unregisterListener(holder[0]);
                List<Object> values = new java.util.ArrayList<>();
                for (float v : e.values) values.add((double) v);
                deliver(fn, values);
            }
            public void onAccuracyChanged(android.hardware.Sensor sensor, int acc) {}
        };
        sm.registerListener(holder[0], s, android.hardware.SensorManager.SENSOR_DELAY_NORMAL);
        return null;
    }

    private static android.database.sqlite.SQLiteDatabase db() {
        android.database.sqlite.SQLiteDatabase d = activity.openOrCreateDatabase(
                "sahl.db", android.content.Context.MODE_PRIVATE, null);
        d.execSQL("CREATE TABLE IF NOT EXISTS kv (k TEXT PRIMARY KEY, v TEXT)");
        return d;
    }

    /** احفظ_في_قاعدة(مفتاح، قيمة): SQLite على الهاتف. */
    public static Object dbSave(Object key, Object value) {
        if (activity == null) return value;
        android.content.ContentValues cv = new android.content.ContentValues();
        cv.put("k", text(key));
        cv.put("v", text(value));
        db().insertWithOnConflict("kv", null, cv,
                android.database.sqlite.SQLiteDatabase.CONFLICT_REPLACE);
        return value;
    }

    /** اقرا_من_قاعدة(مفتاح، افتراضي). */
    public static Object dbLoad(Object key, Object def) {
        if (activity == null) return def;
        android.database.Cursor c = db().rawQuery(
                "SELECT v FROM kv WHERE k = ?", new String[]{text(key)});
        Object result = def;
        if (c.moveToFirst()) result = c.getString(0);
        c.close();
        return result;
    }
}
