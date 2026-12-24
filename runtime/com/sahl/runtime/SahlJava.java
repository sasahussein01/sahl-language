package com.sahl.runtime;

import java.lang.reflect.Array;
import java.lang.reflect.Constructor;
import java.lang.reflect.Field;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.lang.reflect.InvocationHandler;
import java.lang.reflect.Modifier;
import java.lang.reflect.Proxy;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collection;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.HashSet;

/**
 * موجة 20 — تداخل جافا مكتوب النوع (typed Java interop).
 *
 * بينادي أي صنف عام في مكتبة مربوطة فعلاً (Maven/AAR) أو في
 * أندرويد/JDK بالانعكاس، من كود سهل بس — من غير كتابة Java.
 * صورتان: استنتاج (جافا_ثابت/جافا_نادي/جافا_انشئ) بيختار أنسب
 * overload بدرجات تحويل، ومكتوبة (‎*_مكتوب) بتاخد قائمة أنواع
 * صريحة ["long","java.lang.String"] فمفيش غموض أبداً.
 *
 * تحويل القيم: رقم سهل (Long/Double) <-> بدائيات ومغلّفات،
 * نص/منطقي زي ما هم، قائمة سهل -> مصفوفة/List، قاموس -> Map،
 * والراجع العكس؛ أي كائن تاني بيفضل مقبض معتم (opaque) يعدي
 * لنداءات جافا_نادي/جافا_حقل. موجة 33: دالة سهل بتتحول
 * callback جافا لأي واجهة SAM (دالة مجردة واحدة) بـProxy —
 * صراحة بـرد_جافا أو تلقائياً لما معامل/حقل نوعه واجهة SAM.
 * الواجهات متعددة الدوال المجردة مرفوضة بصراحة.
 *
 * أمان: ده كود المطوّر نفسه جوه تطبيقه، نفس قوة Java بالظبط.
 * قائمة منع صغيرة لأصناف تنفيذ العمليات/الخروج/الانعكاس نفسه
 * عشان الغلطة ماتبقاش كارثة؛ مش صندوق رمل.
 */
public final class SahlJava {
    private SahlJava() {}

    private static final Set<String> DENIED = new HashSet<>(Arrays.asList(
            "java.lang.Runtime", "java.lang.ProcessBuilder",
            "java.lang.System", "java.lang.ClassLoader",
            "java.lang.Thread", "java.lang.reflect.Method",
            "java.lang.reflect.Field", "java.lang.reflect.Constructor"));

    private static RuntimeException err(String msg) {
        return new RuntimeException("جافا: " + msg);
    }

    // ---------------- أصناف وأنواع ----------------
    public static Object classHandle(Object name) {
        Class<?> c = resolveClass(String.valueOf(name));
        Map<String, Object> h = new LinkedHashMap<>();
        h.put("__java_class__", c.getName());
        return h;
    }

    static Class<?> resolveClass(String name) {
        if (name == null) throw err("اسم الصنف فاضي");
        String n = name.trim();
        switch (n) {
            case "long": return long.class;
            case "int": return int.class;
            case "double": return double.class;
            case "float": return float.class;
            case "boolean": return boolean.class;
            case "byte": return byte.class;
            case "short": return short.class;
            case "char": return char.class;
            case "void": return void.class;
            case "نص": case "string": return String.class;
            case "رقم": case "number": return Number.class;
            case "منطقي": case "bool": return Boolean.class;
            case "قائمة": case "list": return List.class;
            case "قاموس": case "map": return Map.class;
            case "كائن": case "object": return Object.class;
            default: break;
        }
        if (n.endsWith("[]")) {
            Class<?> comp = resolveClass(n.substring(0, n.length() - 2));
            return Array.newInstance(comp, 0).getClass();
        }
        if (DENIED.contains(n) || n.startsWith("java.lang.reflect."))
            throw err("الصنف «" + n + "» ممنوع من تداخل سهل "
                    + "(تنفيذ عمليات/انعكاس) — استخدم واجهة سهل");
        try {
            return Class.forName(n);
        } catch (ClassNotFoundException e) {
            throw err("مفيش صنف اسمه «" + n + "» — اتأكد إن المكتبة "
                    + "مربوطة في dependencies والاسم كامل بالحزمة");
        }
    }

    private static Class<?> targetClass(Object target) {
        if (target instanceof String) return resolveClass((String) target);
        if (target instanceof Map) {
            Object cn = ((Map<?, ?>) target).get("__java_class__");
            if (cn != null) return resolveClass(String.valueOf(cn));
        }
        if (target == null) throw err("الهدف فاضي (لا)");
        return target.getClass();
    }

    private static boolean isClassTarget(Object target) {
        return target instanceof String
                || (target instanceof Map
                    && ((Map<?, ?>) target).containsKey("__java_class__"));
    }

    public static Object typeName(Object v) {
        if (v == null) return "لا";
        if (isClassTarget(v)) return targetClass(v).getName();
        if (Proxy.isProxyClass(v.getClass())
                && v.getClass().getInterfaces().length > 0)
            return v.getClass().getInterfaces()[0].getName();
        return v.getClass().getName();
    }

    public static Object isInstance(Object v, Object className) {
        if (v == null) return false;
        return resolveClass(String.valueOf(className)).isInstance(v);
    }

    // ---------------- تحويل قيم ----------------
    /** درجة تحويل قيمة سهل لنوع جافا: -1 مستحيل، الأقل أفضل. */
    private static int score(Object v, Class<?> t) {
        if (v == null) return t.isPrimitive() ? -1 : 5;
        if (t == Object.class) return 9;
        if (v instanceof Boolean)
            return (t == boolean.class || t == Boolean.class) ? 0 : -1;
        if (v instanceof String) {
            if (t == String.class) return 0;
            if (t == CharSequence.class) return 1;
            if (t == char.class || t == Character.class)
                return ((String) v).length() == 1 ? 1 : -1;
            return -1;
        }
        if (v instanceof Number) {
            boolean integral = v instanceof Long || v instanceof Integer
                    || v instanceof Short || v instanceof Byte;
            if (t == long.class || t == Long.class) return integral ? 0 : 4;
            if (t == int.class || t == Integer.class) return integral ? 1 : 5;
            if (t == double.class || t == Double.class) return integral ? 2 : 0;
            if (t == float.class || t == Float.class) return integral ? 3 : 1;
            if (t == short.class || t == Short.class) return integral ? 4 : -1;
            if (t == byte.class || t == Byte.class) return integral ? 5 : -1;
            if (t == Number.class) return 3;
            return -1;
        }
        if (v instanceof List) {
            if (t.isArray()) return 1;
            if (Collection.class.isAssignableFrom(t)) return 2;
            return -1;
        }
        if (isSahlFn(v)) return samMethod(t) != null ? 1 : -1;
        if (v instanceof Map) {
            if (isClassTarget(v)) return t == Class.class ? 0 : -1;
            return Map.class.isAssignableFrom(t) ? 1 : -1;
        }
        if (t.isInstance(v)) return t == v.getClass() ? 0 : 2;
        return -1;
    }

    private static Object convert(Object v, Class<?> t) {
        if (v == null) return null;
        if (t == long.class || t == Long.class)
            return ((Number) v).longValue();
        if (t == int.class || t == Integer.class)
            return ((Number) v).intValue();
        if (t == double.class || t == Double.class)
            return ((Number) v).doubleValue();
        if (t == float.class || t == Float.class)
            return ((Number) v).floatValue();
        if (t == short.class || t == Short.class)
            return ((Number) v).shortValue();
        if (t == byte.class || t == Byte.class)
            return ((Number) v).byteValue();
        if ((t == char.class || t == Character.class) && v instanceof String)
            return ((String) v).charAt(0);
        if (t.isArray() && v instanceof List) {
            List<?> list = (List<?>) v;
            Object arr = Array.newInstance(t.getComponentType(), list.size());
            for (int i = 0; i < list.size(); i++)
                Array.set(arr, i, convert(list.get(i), t.getComponentType()));
            return arr;
        }
        if (Collection.class.isAssignableFrom(t) && v instanceof List)
            return new ArrayList<>((List<?>) v);
        if (t == Class.class && isClassTarget(v)) return targetClass(v);
        if (isSahlFn(v) && samMethod(t) != null) return callbackFor(t, v);
        return v;
    }

    /** راجع جافا -> قيمة سهل (أرقام/نص/منطقي/قائمة/قاموس/معتم). */
    static Object fromJava(Object v) {
        if (v == null || v instanceof String || v instanceof Boolean
                || v instanceof Long || v instanceof Double) return v;
        if (v instanceof Number) {
            Number n = (Number) v;
            if (v instanceof Float || v instanceof Double)
                return n.doubleValue();
            return n.longValue();
        }
        if (v instanceof Character) return v.toString();
        if (v instanceof Enum) return ((Enum<?>) v).name();
        if (v.getClass().isArray()) {
            int len = Array.getLength(v);
            List<Object> out = new ArrayList<>(len);
            for (int i = 0; i < len; i++) out.add(fromJava(Array.get(v, i)));
            return out;
        }
        if (v instanceof Collection) {
            List<Object> out = new ArrayList<>();
            for (Object e : (Collection<?>) v) out.add(fromJava(e));
            return out;
        }
        if (v instanceof Map) {
            Map<String, Object> out = new LinkedHashMap<>();
            for (Map.Entry<?, ?> e : ((Map<?, ?>) v).entrySet())
                out.put(String.valueOf(e.getKey()), fromJava(e.getValue()));
            return out;
        }
        return v; // مقبض معتم
    }

    private static List<?> argList(Object args) {
        if (args == null) return new ArrayList<>();
        if (args instanceof List) return (List<?>) args;
        List<Object> one = new ArrayList<>();
        one.add(args);
        return one;
    }

    private static Class<?>[] signature(Object types) {
        List<?> list = argList(types);
        Class<?>[] out = new Class<?>[list.size()];
        for (int i = 0; i < list.size(); i++)
            out[i] = resolveClass(String.valueOf(list.get(i)));
        return out;
    }

    private static Object[] convertAll(List<?> args, Class<?>[] params,
                                       boolean varargs) {
        Object[] out = new Object[params.length];
        for (int i = 0; i < params.length; i++) {
            if (varargs && i == params.length - 1) {
                Class<?> comp = params[i].getComponentType();
                int rest = Math.max(0, args.size() - i);
                // قائمة واحدة أخيرة = المصفوفة نفسها
                if (rest == 1 && args.get(i) instanceof List) {
                    out[i] = convert(args.get(i), params[i]);
                } else {
                    Object arr = Array.newInstance(comp, rest);
                    for (int j = 0; j < rest; j++)
                        Array.set(arr, j, convert(args.get(i + j), comp));
                    out[i] = arr;
                }
            } else {
                out[i] = convert(args.get(i), params[i]);
            }
        }
        return out;
    }

    private static int matchScore(List<?> args, Class<?>[] params,
                                  boolean varargs) {
        if (varargs) {
            if (args.size() < params.length - 1) return -1;
        } else if (args.size() != params.length) return -1;
        int total = 0;
        for (int i = 0; i < params.length; i++) {
            if (varargs && i == params.length - 1) {
                Class<?> comp = params[i].getComponentType();
                if (args.size() == params.length
                        && args.get(i) instanceof List) {
                    total += 1;
                    continue;
                }
                for (int j = i; j < args.size(); j++) {
                    int s = score(args.get(j), comp);
                    if (s < 0) return -1;
                    total += s;
                }
            } else {
                int s = score(args.get(i), params[i]);
                if (s < 0) return -1;
                total += s;
            }
        }
        return total + (varargs ? 3 : 0);
    }

    private static String describe(String name, List<?> args) {
        StringBuilder sb = new StringBuilder(name).append('(');
        for (int i = 0; i < args.size(); i++) {
            if (i > 0) sb.append(", ");
            Object a = args.get(i);
            sb.append(a == null ? "null" : a.getClass().getSimpleName());
        }
        return sb.append(')').toString();
    }

    private static Object unwrap(InvocationTargetException e, String what) {
        Throwable cause = e.getCause() == null ? e : e.getCause();
        throw err(what + " رمى " + cause.getClass().getSimpleName()
                + (cause.getMessage() != null ? ": " + cause.getMessage() : ""));
    }

    // ---------------- نداءات ----------------
    private static Object callMethod(Object target, Object method,
                                     Object args, Object types) {
        Class<?> cls = targetClass(target);
        boolean staticCall = isClassTarget(target);
        String name = String.valueOf(method);
        List<?> argv = argList(args);
        try {
            if (types != null) {
                Class<?>[] sig = signature(types);
                Method m = cls.getMethod(name, sig);
                if (staticCall != Modifier.isStatic(m.getModifiers()))
                    throw err("الدالة «" + name + "» في " + cls.getName()
                            + (Modifier.isStatic(m.getModifiers())
                               ? " ثابتة — استخدم جافا_ثابت"
                               : " مش ثابتة — استخدم جافا_نادي على كائن"));
                return fromJava(m.invoke(staticCall ? null : target,
                        convertAll(argv, sig, m.isVarArgs())));
            }
            Method best = null;
            int bestScore = Integer.MAX_VALUE;
            boolean ambiguous = false;
            for (Method m : cls.getMethods()) {
                if (!m.getName().equals(name)) continue;
                if (Modifier.isStatic(m.getModifiers()) != staticCall) continue;
                int s = matchScore(argv, m.getParameterTypes(), m.isVarArgs());
                if (s < 0) continue;
                if (s < bestScore) {
                    best = m; bestScore = s; ambiguous = false;
                } else if (s == bestScore && best != null
                        && !Arrays.equals(m.getParameterTypes(),
                                          best.getParameterTypes())) {
                    ambiguous = true;
                }
            }
            if (best == null)
                throw err("مفيش دالة عامة " + describe(name, argv)
                        + " في " + cls.getName()
                        + " — جرّب الصورة المكتوبة بأنواع صريحة");
            if (ambiguous)
                throw err("نداء غامض " + describe(name, argv) + " في "
                        + cls.getName() + " — استخدم الصورة المكتوبة "
                        + "بأنواع صريحة عشان تختار overload بعينه");
            return fromJava(best.invoke(staticCall ? null : target,
                    convertAll(argv, best.getParameterTypes(),
                               best.isVarArgs())));
        } catch (NoSuchMethodException e) {
            throw err("مفيش دالة " + describe(name, argv) + " بالموقّع "
                    + "المكتوب في " + cls.getName());
        } catch (InvocationTargetException e) {
            return unwrap(e, name);
        } catch (IllegalAccessException e) {
            throw err("الدالة «" + name + "» مش متاحة (مش عامة) في "
                    + cls.getName());
        }
    }

    public static Object callStatic(Object cls, Object method, Object args) {
        if (!isClassTarget(cls))
            throw err("جافا_ثابت بتاخد اسم صنف أو صنف_جافا(...)");
        return callMethod(cls, method, args, null);
    }

    public static Object callStaticTyped(Object cls, Object method,
                                         Object types, Object args) {
        if (!isClassTarget(cls))
            throw err("جافا_ثابت_مكتوب بتاخد اسم صنف أو صنف_جافا(...)");
        return callMethod(cls, method, args, types);
    }

    public static Object callInstance(Object obj, Object method, Object args) {
        if (isClassTarget(obj))
            throw err("جافا_نادي بتاخد كائن — للثابت استخدم جافا_ثابت");
        return callMethod(obj, method, args, null);
    }

    public static Object callInstanceTyped(Object obj, Object method,
                                           Object types, Object args) {
        if (isClassTarget(obj))
            throw err("جافا_نادي_مكتوب بتاخد كائن — للثابت جافا_ثابت_مكتوب");
        return callMethod(obj, method, args, types);
    }

    private static Object construct(Object cls, Object args, Object types) {
        Class<?> c = targetClass(cls);
        List<?> argv = argList(args);
        try {
            if (types != null) {
                Class<?>[] sig = signature(types);
                Constructor<?> ctor = c.getConstructor(sig);
                return ctor.newInstance(convertAll(argv, sig,
                                                   ctor.isVarArgs()));
            }
            Constructor<?> best = null;
            int bestScore = Integer.MAX_VALUE;
            boolean ambiguous = false;
            for (Constructor<?> ctor : c.getConstructors()) {
                int s = matchScore(argv, ctor.getParameterTypes(),
                                   ctor.isVarArgs());
                if (s < 0) continue;
                if (s < bestScore) {
                    best = ctor; bestScore = s; ambiguous = false;
                } else if (s == bestScore) ambiguous = true;
            }
            if (best == null)
                throw err("مفيش منشئ عام " + describe(c.getSimpleName(), argv)
                        + " — جرّب جافا_انشئ_مكتوب بأنواع صريحة");
            if (ambiguous)
                throw err("منشئ غامض في " + c.getName()
                        + " — استخدم جافا_انشئ_مكتوب بأنواع صريحة");
            return best.newInstance(convertAll(argv,
                    best.getParameterTypes(), best.isVarArgs()));
        } catch (NoSuchMethodException e) {
            throw err("مفيش منشئ بالموقّع المكتوب في " + c.getName());
        } catch (InvocationTargetException e) {
            return unwrap(e, c.getSimpleName());
        } catch (ReflectiveOperationException e) {
            throw err("مش قادر أنشئ " + c.getName() + ": " + e.getMessage());
        }
    }

    public static Object construct(Object cls, Object args) {
        return construct(cls, args, null);
    }

    public static Object constructTyped(Object cls, Object types, Object args) {
        return construct(cls, args, types);
    }


    // ---------------- رد نداء SAM (موجة 33) ----------------
    /** دالة سهل مولّدة بتنفذ SahlRT.SahlFn — فحص بالاسم عشان
     *  SahlJava يفضل قابل للترجمة لوحده من غير باقي runtime. */
    static boolean isSahlFn(Object v) {
        if (v == null) return false;
        for (Class<?> c = v.getClass(); c != null; c = c.getSuperclass())
            for (Class<?> i : c.getInterfaces())
                if (i.getName().equals("com.sahl.runtime.SahlRT$SahlFn"))
                    return true;
        return false;
    }

    private static Object callSahlFn(Object fn, Object[] args) {
        try {
            // نداء عبر واجهة SahlFn نفسها: صنف اللامدا المولّد
            // مش عام فالانعكاس عليه مباشرة بيترفض.
            Method call = null;
            for (Class<?> c = fn.getClass(); c != null && call == null;
                    c = c.getSuperclass())
                for (Class<?> i : c.getInterfaces())
                    if (i.getName().equals(
                            "com.sahl.runtime.SahlRT$SahlFn"))
                        call = i.getMethod("call", Object[].class);
            if (call == null)
                throw err("ده مش دالة سهل عشان تتنادى");
            return call.invoke(fn, (Object) args);
        } catch (InvocationTargetException e) {
            Throwable cause = e.getCause() == null ? e : e.getCause();
            if (cause instanceof RuntimeException)
                throw (RuntimeException) cause;
            throw err("رد النداء رمى " + cause.getClass().getSimpleName()
                    + (cause.getMessage() != null
                       ? ": " + cause.getMessage() : ""));
        } catch (ReflectiveOperationException e) {
            throw err("مش قادر أنادي دالة سهل: " + e.getMessage());
        }
    }

    /** الدالة المجردة الوحيدة لو الواجهة SAM، وإلا null. دوال
     *  Object العامة (equals/hashCode/toString) مش بتتحسب. */
    static Method samMethod(Class<?> t) {
        if (t == null || !t.isInterface()) return null;
        Method found = null;
        for (Method m : t.getMethods()) {
            if (!Modifier.isAbstract(m.getModifiers())) continue;
            String n = m.getName();
            if ((n.equals("equals") && m.getParameterCount() == 1)
                    || (n.equals("hashCode") && m.getParameterCount() == 0)
                    || (n.equals("toString") && m.getParameterCount() == 0))
                continue;
            if (found != null) return null;  // أكتر من دالة مجردة
            found = m;
        }
        return found;
    }

    private static Object callbackFor(final Class<?> iface, final Object fn) {
        final Method sam = samMethod(iface);
        if (sam == null)
            throw err("الواجهة «" + iface.getName() + "» مش SAM "
                    + "(لازم دالة مجردة واحدة بالظبط) — رد النداء "
                    + "بيشتغل على واجهات الدالة الواحدة بس زي "
                    + "java.lang.Runnable وjava.util.Comparator");
        if (!isSahlFn(fn))
            throw err("رد_جافا بياخد دالة سهل، جاله "
                    + (fn == null ? "لا" : fn.getClass().getSimpleName()));
        InvocationHandler handler = (proxy, method, argv) -> {
            String n = method.getName();
            if (n.equals("equals") && method.getParameterCount() == 1)
                return proxy == argv[0];
            if (n.equals("hashCode") && method.getParameterCount() == 0)
                return System.identityHashCode(proxy);
            if (n.equals("toString") && method.getParameterCount() == 0)
                return "رد_جافا(" + iface.getName() + ")";
            if (!method.equals(sam) && !n.equals(sam.getName()))
                throw err("الواجهة «" + iface.getName() + "» دالتها "
                        + "المجردة «" + sam.getName() + "» بس");
            Object[] in = argv == null ? new Object[0] : argv;
            Object[] sahlArgs = new Object[in.length];
            for (int i = 0; i < in.length; i++)
                sahlArgs[i] = fromJava(in[i]);
            Object result = callSahlFn(fn, sahlArgs);
            Class<?> ret = sam.getReturnType();
            if (ret == void.class) return null;
            if (result == null) {
                if (ret.isPrimitive())
                    throw err("رد النداء رجع لا والدالة «" + sam.getName()
                            + "» لازم ترجع " + ret.getSimpleName());
                return null;
            }
            if (score(result, ret) < 0)
                throw err("رد النداء رجع قيمة مش مناسبة لنوع راجع «"
                        + sam.getName() + "» (" + ret.getSimpleName() + ")");
            return convert(result, ret);
        };
        return Proxy.newProxyInstance(iface.getClassLoader(),
                new Class<?>[] {iface}, handler);
    }

    /** رد_جافا("java.lang.Runnable", دالة) — مقبض واجهة SAM حقيقي. */
    public static Object callback(Object ifaceName, Object fn) {
        Class<?> iface = resolveClass(String.valueOf(ifaceName));
        if (iface.isInstance(fn)) return fn;
        return callbackFor(iface, fn);
    }

    /** معلومات_رد_جافا: هل الواجهة SAM وإيه دالتها؟ */
    public static Object samInfo(Object ifaceName) {
        Class<?> iface = resolveClass(String.valueOf(ifaceName));
        Method sam = samMethod(iface);
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("واجهة", iface.getName());
        out.put("interface", iface.getName());
        out.put("هل_واجهة", iface.isInterface());
        out.put("is_interface", iface.isInterface());
        out.put("هل_سام", sam != null);
        out.put("is_sam", sam != null);
        out.put("دالة", sam == null ? null : sam.getName());
        out.put("method", sam == null ? null : sam.getName());
        List<Object> params = new ArrayList<>();
        if (sam != null)
            for (Class<?> pt : sam.getParameterTypes())
                params.add(pt.getName());
        out.put("معاملات", params);
        out.put("params", params);
        out.put("راجع", sam == null ? null
                : sam.getReturnType().getName());
        out.put("returns", sam == null ? null
                : sam.getReturnType().getName());
        return out;
    }

    // ---------------- حقول ----------------
    private static Field fieldOf(Object target, Object field) {
        Class<?> cls = targetClass(target);
        try {
            Field f = cls.getField(String.valueOf(field));
            boolean staticField = Modifier.isStatic(f.getModifiers());
            if (isClassTarget(target) != staticField)
                throw err("الحقل «" + field + "» في " + cls.getName()
                        + (staticField ? " ثابت — هاته باسم الصنف"
                                       : " مش ثابت — هاته من كائن"));
            return f;
        } catch (NoSuchFieldException e) {
            throw err("مفيش حقل عام «" + field + "» في " + cls.getName());
        }
    }

    public static Object getField(Object target, Object field) {
        try {
            Field f = fieldOf(target, field);
            return fromJava(f.get(isClassTarget(target) ? null : target));
        } catch (IllegalAccessException e) {
            throw err("الحقل «" + field + "» مش متاح");
        }
    }

    public static Object setField(Object target, Object field, Object value) {
        try {
            Field f = fieldOf(target, field);
            if (Modifier.isFinal(f.getModifiers()))
                throw err("الحقل «" + field + "» ثابت (final) مايتعدلش");
            if (score(value, f.getType()) < 0)
                throw err("قيمة مش مناسبة لنوع الحقل «" + field + "» ("
                        + f.getType().getSimpleName() + ")");
            f.set(isClassTarget(target) ? null : target,
                  convert(value, f.getType()));
            return true;
        } catch (IllegalAccessException e) {
            throw err("الحقل «" + field + "» مش متاح للتعديل");
        }
    }

    /** كتالوج صنف: دوال/حقول/منشئات عامة بموقّعاتها (لاكتشاف المكتبة). */
    public static Object catalog(Object cls) {
        Class<?> c = targetClass(cls);
        List<Object> methods = new ArrayList<>();
        for (Method m : c.getMethods()) {
            if (m.getDeclaringClass() == Object.class) continue;
            methods.add(sig(m.getName(), m.getParameterTypes(),
                            m.getReturnType(),
                            Modifier.isStatic(m.getModifiers())));
        }
        List<Object> fields = new ArrayList<>();
        for (Field f : c.getFields())
            fields.add(f.getType().getSimpleName() + " " + f.getName()
                    + (Modifier.isStatic(f.getModifiers()) ? " (ثابت)" : ""));
        List<Object> ctors = new ArrayList<>();
        for (Constructor<?> ctor : c.getConstructors())
            ctors.add(sig(c.getSimpleName(), ctor.getParameterTypes(),
                          null, false));
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("صنف", c.getName());
        out.put("class", c.getName());
        out.put("دوال", methods);
        out.put("methods", methods);
        out.put("حقول", fields);
        out.put("fields", fields);
        out.put("منشئات", ctors);
        out.put("constructors", ctors);
        return out;
    }

    private static String sig(String name, Class<?>[] params,
                              Class<?> ret, boolean isStatic) {
        StringBuilder sb = new StringBuilder();
        if (isStatic) sb.append("static ");
        if (ret != null) sb.append(ret.getSimpleName()).append(' ');
        sb.append(name).append('(');
        for (int i = 0; i < params.length; i++) {
            if (i > 0) sb.append(", ");
            sb.append(params[i].getName());
        }
        return sb.append(')').toString();
    }
}
