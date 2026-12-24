package com.sahl.runtime;

import android.view.View;
import android.view.ViewGroup;
import android.widget.TextView;

import java.io.ByteArrayOutputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * موجة 27 — معمارية تطبيق: حالة مشتقة/تأثير/دفعة، حراس تنقل
 * وروابط عميقة بأنماط، نموذج عرض وحالة بيانات، حاويات حقن
 * ونطاقات وبدائل اختبار، مساعدات اختبار واجهة على الشجرة
 * الحقيقية. نفس دلالات sahl_lang/wave27_arch.py والمفسر.
 * حدود صريحة: نموذج العرض بيعدي التنقل مش موت العملية (مش
 * AndroidX ViewModel)، الحراس متزامنة بس، اختبار الواجهة جوه
 * العملية ومتزامن (مش Espresso/UIAutomator).
 */
public final class SahlWave27 {
    private SahlWave27() {}

    private static RuntimeException err(String msg) {
        return new RuntimeException(msg);
    }

    private static Map<String, Object> map(Object... p) {
        Map<String, Object> m = new LinkedHashMap<>();
        for (int i = 0; i + 1 < p.length; i += 2)
            m.put(String.valueOf(p[i]), p[i + 1]);
        return m;
    }

    private static void need(Object[] a, int lo, int hi, String name) {
        if (a.length < lo || a.length > hi)
            throw err("الدالة «" + name + "» بتاخد "
                    + (lo == hi ? String.valueOf(lo) : lo + ".." + hi)
                    + " قيمة، جالها " + a.length);
    }

    private static String text(Object v) {
        return v == null ? "" : SahlRT.text(v);
    }

    private static boolean callable(Object v) {
        return v instanceof SahlRT.SahlFn;
    }

    private static Object copyValue(Object v) {
        if (v instanceof Map) {
            Map<String, Object> out = new LinkedHashMap<>();
            for (Map.Entry<?, ?> e : ((Map<?, ?>) v).entrySet())
                out.put(text(e.getKey()), copyValue(e.getValue()));
            return out;
        }
        if (v instanceof List) {
            List<Object> out = new ArrayList<>();
            for (Object x : (List<?>) v) out.add(copyValue(x));
            return out;
        }
        return v;
    }

    /** بيتنادى من SahlUI.setup: سجلات الموجة تبدأ نضيفة كل إنشاء. */
    public static void resetAll() {
        EFFECTS.clear(); nextEffect = 1;
        GLOBAL_GUARDS.clear(); PAGE_GUARDS.clear();
        denyReason = ""; lastNav = new LinkedHashMap<>();
        DEEP_ROUTES.clear(); VIEW_MODELS.clear();
        GLOBAL_DI.services.clear(); RESOLVING.clear();
        TEST_NODES.clear();
        batchDepth = 0; BATCH_PENDING.clear(); flushSeen = null;
    }

    // ---------- حالة مشتقة/تأثير/دفعة ----------
    private static int batchDepth = 0;
    private static final LinkedHashSet<SahlUI.State> BATCH_PENDING =
            new LinkedHashSet<>();
    private static Set<Object> flushSeen = null;

    static boolean batching() { return batchDepth > 0; }
    static void queueBatch(SahlUI.State st) { BATCH_PENDING.add(st); }

    /** إشعار حالة: مناطق معتمدة، ثم مشتقات/تأثيرات، ثم مشتركين. */
    static void notifyState(SahlUI.State st) {
        for (SahlUI.ReactiveRegion region
                : new ArrayList<>(st.dependents))
            region.scheduleRebuild();
        for (Runnable hook : new ArrayList<>(st.derived)) hook.run();
        for (Object fn : new ArrayList<>(st.listeners.values())) {
            try { SahlRT.callFn(fn, st.value); }
            catch (Throwable e) {
                SahlRT.print("خطأ في عند_تغير_الحالة: " + e.getMessage());
            }
        }
    }

    private static List<SahlUI.State> asDeps(Object v, String name) {
        if (!(v instanceof List) || ((List<?>) v).isEmpty())
            throw err("«" + name + "» مستنية قائمة حالات معتمدة مش "
                    + "فاضية: " + name + "([حالة1، حالة2]، دالة(...) "
                    + "{ ... })");
        List<SahlUI.State> deps = new ArrayList<>();
        for (Object x : (List<?>) v) {
            if (!(x instanceof SahlUI.State))
                throw err("«" + name + "» الاعتماديات لازم تكون حالات "
                        + "من تفاعلي(...)، جالها: " + text(x));
            deps.add((SahlUI.State) x);
        }
        return deps;
    }

    private static Object[] depValues(List<SahlUI.State> deps) {
        Object[] values = new Object[deps.size()];
        for (int i = 0; i < deps.size(); i++) values[i] = deps.get(i).value;
        return values;
    }

    /** مشتق([حالات]، دالة(قيم...)): حالة للقراءة بس بتتحدث تلقائياً. */
    public static Object computedState(Object... a) {
        need(a, 2, 2, "مشتق");
        final List<SahlUI.State> deps = asDeps(a[0], "مشتق");
        if (!callable(a[1]))
            throw err("«مشتق» مستنية دالة حساب تاني قيمة");
        final Object fn = a[1];
        final SahlUI.State state = new SahlUI.State(
                SahlRT.callFn(fn, depValues(deps)));
        state.computed = true;
        Runnable recompute = () -> {
            if (flushSeen != null && !flushSeen.add(state)) return;
            SahlUI.setStateInternal(state,
                    SahlRT.callFn(fn, depValues(deps)));
        };
        for (SahlUI.State dep : deps) dep.derived.add(recompute);
        return state;
    }

    private static final class Effect {
        List<SahlUI.State> deps; Object fn; Object cleanup;
        boolean cancelled; Runnable run;
    }
    private static final Map<Long, Effect> EFFECTS = new LinkedHashMap<>();
    private static long nextEffect = 1;

    /** تأثير([حالات]، دالة): بيشتغل فوراً ومع كل تغير؛ رجوعه
     *  دالة تنظيف اختيارية بتتنادى قبل إعادة التشغيل/الإلغاء. */
    public static Object effect(Object... a) {
        need(a, 2, 2, "تأثير");
        final Effect record = new Effect();
        record.deps = asDeps(a[0], "تأثير");
        if (!callable(a[1])) throw err("«تأثير» مستنية دالة تاني قيمة");
        record.fn = a[1];
        final long id = nextEffect++;
        record.run = () -> {
            if (record.cancelled) return;
            if (flushSeen != null
                    && !flushSeen.add("effect:" + id)) return;
            if (record.cleanup != null) {
                Object cleanup = record.cleanup;
                record.cleanup = null;
                SahlRT.callFn(cleanup);
            }
            Object result = SahlRT.callFn(record.fn,
                    depValues(record.deps));
            if (callable(result)) record.cleanup = result;
        };
        EFFECTS.put(id, record);
        for (SahlUI.State dep : record.deps) dep.derived.add(record.run);
        record.run.run();
        return id;
    }

    public static Object cancelEffect(Object... a) {
        need(a, 1, 1, "الغ_تأثير");
        if (!(a[0] instanceof Number)) return false;
        Effect record = EFFECTS.remove(((Number) a[0]).longValue());
        if (record == null) return false;
        record.cancelled = true;
        for (SahlUI.State dep : record.deps)
            dep.derived.remove(record.run);
        if (record.cleanup != null) SahlRT.callFn(record.cleanup);
        return true;
    }

    /** دفعة_حالة(دالة): تجميع إشعارات التغييرات لمرة واحدة. */
    public static Object batchState(Object... a) {
        need(a, 1, 1, "دفعة_حالة");
        if (!callable(a[0])) throw err("«دفعة_حالة» مستنية دالة");
        batchDepth++;
        try {
            return SahlRT.callFn(a[0]);
        } finally {
            batchDepth--;
            if (batchDepth == 0) {
                List<SahlUI.State> pending =
                        new ArrayList<>(BATCH_PENDING);
                BATCH_PENDING.clear();
                flushSeen = new HashSet<>();
                try {
                    for (SahlUI.State st : pending) notifyState(st);
                } finally {
                    flushSeen = null;
                }
            }
        }
    }

    public static Object previousValue(Object... a) {
        need(a, 1, 1, "قيمة_سابقة");
        if (!(a[0] instanceof SahlUI.State))
            throw err("«قيمة_سابقة» محتاجة حالة من تفاعلي(...)");
        return ((SahlUI.State) a[0]).previous;
    }

    public static Object stateInfo(Object... a) {
        need(a, 1, 1, "معلومات_حالة");
        if (!(a[0] instanceof SahlUI.State))
            throw err("«معلومات_حالة» محتاجة حالة من تفاعلي(...)");
        SahlUI.State st = (SahlUI.State) a[0];
        return map("قيمة", st.value, "value", st.value,
                "سابقة", st.previous, "previous", st.previous,
                "مشتقة", st.computed, "computed", st.computed,
                "مشتركين", (long) st.listeners.size(),
                "listeners", (long) st.listeners.size(),
                "مناطق", (long) st.dependents.size(),
                "regions", (long) st.dependents.size());
    }

    // ---------- حراس تنقل ----------
    private static final List<Object> GLOBAL_GUARDS = new ArrayList<>();
    private static final Map<String, List<Object>> PAGE_GUARDS =
            new LinkedHashMap<>();
    private static String denyReason = "";
    private static Map<String, Object> lastNav = new LinkedHashMap<>();
    private static int redirectDepth = 0;

    public static Object navGuard(Object... a) {
        need(a, 2, 2, "حارس_تنقل");
        String page = text(a[0]).trim();
        if (page.isEmpty() || !callable(a[1]))
            throw err("«حارس_تنقل» مستنية اسم صفحة ودالة قرار: "
                    + "حارس_تنقل(\"محمية\"، دالة(مصدر، هدف، معاملات) "
                    + "{ رجع صح })");
        PAGE_GUARDS.computeIfAbsent(page, k -> new ArrayList<>())
                .add(a[1]);
        return true;
    }

    public static Object globalGuard(Object... a) {
        need(a, 1, 1, "حارس_عام");
        if (!callable(a[0])) throw err("«حارس_عام» مستنية دالة قرار");
        GLOBAL_GUARDS.add(a[0]);
        return true;
    }

    public static Object removeGuard(Object... a) {
        need(a, 0, 1, "الغ_حارس_تنقل");
        if (a.length > 0)
            return PAGE_GUARDS.remove(text(a[0])) != null;
        boolean had = !GLOBAL_GUARDS.isEmpty();
        GLOBAL_GUARDS.clear();
        return had;
    }

    public static Object clearGuards(Object... a) {
        need(a, 0, 0, "امسح_حراس_التنقل");
        GLOBAL_GUARDS.clear(); PAGE_GUARDS.clear();
        return true;
    }

    public static Object listGuards(Object... a) {
        need(a, 0, 0, "حراس_التنقل");
        List<Object> out = new ArrayList<>();
        for (int i = 0; i < GLOBAL_GUARDS.size(); i++)
            out.add(map("صفحة", "*", "page", "*", "عام", true));
        for (Map.Entry<String, List<Object>> e : PAGE_GUARDS.entrySet())
            for (int i = 0; i < e.getValue().size(); i++)
                out.add(map("صفحة", e.getKey(), "page", e.getKey(),
                        "عام", false));
        return out;
    }

    public static Object guardDenyReason(Object... a) {
        need(a, 0, 0, "سبب_منع_تنقل");
        return denyReason;
    }

    public static Object lastNavigation(Object... a) {
        need(a, 0, 0, "آخر_تنقل");
        return new LinkedHashMap<>(lastNav);
    }

    /** قرار الحارس -> {اسمح، تحويل، سبب} بنفس قواعد المفسر. */
    static Map<String, Object> normalizeDecision(Object decision) {
        if (decision == null || Boolean.TRUE.equals(decision))
            return map("اسمح", true, "تحويل", "", "سبب", "");
        if (Boolean.FALSE.equals(decision))
            return map("اسمح", false, "تحويل", "",
                    "سبب", "الحارس منع التنقل");
        if (decision instanceof String) {
            String target = ((String) decision).trim();
            if (target.isEmpty())
                return map("اسمح", true, "تحويل", "", "سبب", "");
            return map("اسمح", false, "تحويل", target,
                    "سبب", "الحارس حول التنقل لـ«" + target + "»");
        }
        if (decision instanceof Map) {
            Map<?, ?> d = (Map<?, ?>) decision;
            Object allow = d.containsKey("اسمح") ? d.get("اسمح")
                    : d.get("allow");
            String redirect = text(d.containsKey("تحويل")
                    ? d.get("تحويل") : d.containsKey("صفحة")
                    ? d.get("صفحة") : d.get("redirect")).trim();
            String reason = text(d.containsKey("سبب")
                    ? d.get("سبب") : d.get("reason")).trim();
            if (!redirect.isEmpty())
                return map("اسمح", false, "تحويل", redirect,
                        "سبب", reason.isEmpty()
                                ? "الحارس حول التنقل لـ«" + redirect + "»"
                                : reason);
            boolean ok = allow == null || SahlRT.truthy(allow);
            return map("اسمح", ok, "تحويل", "",
                    "سبب", !reason.isEmpty() ? reason
                            : ok ? "" : "الحارس منع التنقل");
        }
        throw err("قرار حارس التنقل لازم يكون صح/غلط/اسم صفحة بديلة/"
                + "قاموس {اسمح، تحويل، سبب}، جاله «" + text(decision)
                + "»");
    }

    /**
     * بوابة حراس بيندهها SahlUI قبل أي تنقل: null = كمل،
     * false = ممنوع، true = التحويل اتنفذ خلاص.
     */
    static Boolean guardGate(String from, String to,
                             Map<String, Object> args, String kind) {
        if (to == null || to.equals(from)) return null;
        List<Object> fns = new ArrayList<>(GLOBAL_GUARDS);
        List<Object> pageFns = PAGE_GUARDS.get(to);
        if (pageFns != null) fns.addAll(pageFns);
        if (fns.isEmpty()) return null;
        Map<String, Object> safeArgs = args == null
                ? new LinkedHashMap<>() : new LinkedHashMap<>(args);
        for (Object fn : fns) {
            Map<String, Object> decision = normalizeDecision(
                    SahlRT.callFn(fn, from == null ? "" : from, to,
                            new LinkedHashMap<>(safeArgs)));
            if (Boolean.TRUE.equals(decision.get("اسمح"))) continue;
            denyReason = text(decision.get("سبب"));
            String redirect = text(decision.get("تحويل"));
            lastNav = map("من", from == null ? "" : from, "إلى", to,
                    "مسموح", false, "سبب", denyReason,
                    "تحويل", redirect, "نوع", kind,
                    "from", from == null ? "" : from, "to", to,
                    "allowed", false, "reason", denyReason,
                    "redirect", redirect, "kind", kind);
            if (redirect.isEmpty()) {
                SahlUI.toast("منع تنقل لـ" + to + ": " + denyReason);
                return false;
            }
            if (redirectDepth >= 5) {
                SahlUI.toast("حلقة تحويل حراس تنقل: وقفنا بعد 5");
                return false;
            }
            redirectDepth++;
            try {
                Object ok = SahlUI.navigateWith(redirect, safeArgs);
                return Boolean.TRUE.equals(ok);
            } finally {
                redirectDepth--;
            }
        }
        return null;
    }

    static void recordNav(String from, String to, String kind) {
        if (redirectDepth == 0) denyReason = "";
        lastNav = map("من", from == null ? "" : from, "إلى", to,
                "مسموح", true, "سبب", "", "تحويل", "", "نوع", kind,
                "from", from == null ? "" : from, "to", to,
                "allowed", true, "reason", "", "redirect", "",
                "kind", kind);
    }

    // ---------- روابط عميقة بأنماط ----------
    private static final List<String[]> DEEP_ROUTES = new ArrayList<>();

    static String deepPatternError(String pattern) {
        String raw = pattern == null ? "" : pattern.trim();
        if (raw.isEmpty())
            return "نمط الرابط العميق فاضي — مثال: "
                    + "\"myapp://item/:معرف\"";
        if (raw.contains(" "))
            return "نمط الرابط العميق «" + raw + "» فيه مسافات";
        if (raw.contains("?") || raw.contains("#"))
            return "نمط الرابط العميق «" + raw + "» مينفعش فيه "
                    + "استعلام/جزء (؟/#) — الاستعلام بييجي من الرابط نفسه";
        int schemeEnd = raw.indexOf("://");
        if (schemeEnd >= 0) {
            String scheme = raw.substring(0, schemeEnd);
            String rest = raw.substring(schemeEnd + 3);
            int slash = rest.indexOf('/');
            String host = slash >= 0 ? rest.substring(0, slash) : rest;
            // المخطط والمضيف ASCII بس (موجة 28)
            if (!scheme.matches("[A-Za-z][A-Za-z0-9+.-]*"))
                return "مخطط الرابط العميق «" + scheme
                        + "» لازم حروف لاتينية تبدأ بحرف، مثال: "
                        + "myapp://item/:معرف";
            if (!host.isEmpty() && !host.matches("[A-Za-z0-9.-]+"))
                return "مضيف الرابط العميق «" + host
                        + "» لازم حروف لاتينية وأرقام ونقط وشرط، "
                        + "مثال: myapp://item/:معرف";
        }
        List<String> parts = new ArrayList<>();
        for (String p : raw.split("/")) if (!p.isEmpty()) parts.add(p);
        Set<String> seen = new HashSet<>();
        for (int i = 0; i < parts.size(); i++) {
            String part = parts.get(i);
            if (part.startsWith(":")) {
                String name = part.substring(1);
                if (name.isEmpty() || name.contains(":"))
                    return "معامل رابط عميق غلط «" + part
                            + "» — الشكل :اسم";
                if (!seen.add(name))
                    return "معامل رابط عميق مكرر «:" + name + "»";
            }
            if (part.startsWith("*")) {
                if (i != parts.size() - 1)
                    return "الجزء الشامل (*) لازم يكون آخر جزء في النمط";
                String name = part.length() > 1
                        ? part.substring(1) : "باقي";
                if (!seen.add(name))
                    return "معامل رابط عميق مكرر «" + name + "»";
            }
        }
        return null;
    }

    private static String percentDecode(String s, boolean plusSpace) {
        ByteArrayOutputStream bytes = new ByteArrayOutputStream();
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            if (c == '%' && i + 2 < s.length()) {
                try {
                    bytes.write(Integer.parseInt(
                            s.substring(i + 1, i + 3), 16));
                    i += 2;
                    continue;
                } catch (NumberFormatException ignored) {}
            }
            if (c == '+' && plusSpace) {
                bytes.write(' ');
            } else {
                byte[] encoded = String.valueOf(c)
                        .getBytes(StandardCharsets.UTF_8);
                bytes.write(encoded, 0, encoded.length);
            }
        }
        return new String(bytes.toByteArray(), StandardCharsets.UTF_8);
    }

    private static String percentEncode(String s) {
        StringBuilder out = new StringBuilder();
        for (byte b : s.getBytes(StandardCharsets.UTF_8)) {
            int v = b & 0xFF;
            char c = (char) v;
            if ((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z')
                    || (c >= '0' && c <= '9')
                    || c == '-' || c == '_' || c == '.' || c == '~')
                out.append(c);
            else
                out.append('%').append(String.format("%02X", v));
        }
        return out.toString();
    }

    private static final class DeepSpec {
        String scheme = "", host = "";
        List<String[]> segments = new ArrayList<>();  // نوع، قيمة
    }

    private static DeepSpec parsePattern(String pattern) {
        String error = deepPatternError(pattern);
        if (error != null) throw err(error);
        DeepSpec spec = new DeepSpec();
        String rest = pattern.trim();
        int schemeEnd = rest.indexOf("://");
        if (schemeEnd >= 0) {
            spec.scheme = rest.substring(0, schemeEnd).toLowerCase();
            rest = rest.substring(schemeEnd + 3);
            int slash = rest.indexOf('/');
            if (slash >= 0) {
                spec.host = rest.substring(0, slash).toLowerCase();
                rest = rest.substring(slash + 1);
            } else {
                spec.host = rest.toLowerCase();
                rest = "";
            }
        }
        for (String part : rest.split("/")) {
            if (part.isEmpty()) continue;
            if (part.startsWith(":"))
                spec.segments.add(new String[]{"معامل",
                        part.substring(1)});
            else if (part.startsWith("*"))
                spec.segments.add(new String[]{"شامل",
                        part.length() > 1 ? part.substring(1) : "باقي"});
            else
                spec.segments.add(new String[]{"ثابت",
                        percentDecode(part, false)});
        }
        return spec;
    }

    private static Map<String, Object> splitUrl(String url) {
        String raw = url == null ? "" : url.trim();
        String scheme = "", host = "", rest = raw;
        int schemeEnd = rest.indexOf("://");
        if (schemeEnd >= 0) {
            scheme = rest.substring(0, schemeEnd).toLowerCase();
            rest = rest.substring(schemeEnd + 3);
            int slash = rest.indexOf('/');
            int question = rest.indexOf('?');
            int hostEnd = slash >= 0 ? slash
                    : question >= 0 ? question : rest.length();
            host = rest.substring(0, hostEnd).toLowerCase();
            int colon = host.indexOf(':');
            if (colon >= 0) host = host.substring(0, colon);
            rest = hostEnd < rest.length() ? rest.substring(hostEnd) : "";
        }
        Map<String, Object> query = new LinkedHashMap<>();
        int question = rest.indexOf('?');
        String path = question >= 0 ? rest.substring(0, question) : rest;
        if (question >= 0) {
            String qs = rest.substring(question + 1);
            int hash = qs.indexOf('#');
            if (hash >= 0) qs = qs.substring(0, hash);
            for (String pair : qs.split("&")) {
                if (pair.isEmpty()) continue;
                int eq = pair.indexOf('=');
                String key = eq >= 0 ? pair.substring(0, eq) : pair;
                String value = eq >= 0 ? pair.substring(eq + 1) : "";
                query.put(percentDecode(key, true),
                        percentDecode(value, true));
            }
        }
        int hash = path.indexOf('#');
        if (hash >= 0) path = path.substring(0, hash);
        List<Object> parts = new ArrayList<>();
        for (String p : path.split("/"))
            if (!p.isEmpty()) parts.add(percentDecode(p, false));
        return map("scheme", scheme, "host", host,
                "parts", parts, "query", query);
    }

    @SuppressWarnings("unchecked")
    static Map<String, Object> matchDeep(String pattern, String url) {
        DeepSpec spec = parsePattern(pattern);
        Map<String, Object> parsed = splitUrl(url);
        if (!spec.scheme.isEmpty()
                && !spec.scheme.equals(parsed.get("scheme")))
            return null;
        if (!spec.host.isEmpty() && !spec.host.equals(parsed.get("host")))
            return null;
        List<Object> parts = (List<Object>) parsed.get("parts");
        Map<String, Object> params = new LinkedHashMap<>();
        for (int i = 0; i < spec.segments.size(); i++) {
            String kind = spec.segments.get(i)[0];
            String value = spec.segments.get(i)[1];
            if ("شامل".equals(kind)) {
                StringBuilder rest = new StringBuilder();
                for (int j = i; j < parts.size(); j++) {
                    if (rest.length() > 0) rest.append('/');
                    rest.append(parts.get(j));
                }
                params.put(value, rest.toString());
                return params;
            }
            if (i >= parts.size()) return null;
            if ("ثابت".equals(kind) && !value.equals(parts.get(i)))
                return null;
            if ("معامل".equals(kind)) params.put(value, parts.get(i));
        }
        return parts.size() == spec.segments.size() ? params : null;
    }

    public static Object defineDeepRoute(Object... a) {
        need(a, 2, 2, "عرف_رابط_عميق");
        String pattern = text(a[0]).trim();
        parsePattern(pattern);
        String page = text(a[1]).trim();
        if (page.isEmpty())
            throw err("«عرف_رابط_عميق» اسم الصفحة فاضي");
        DEEP_ROUTES.removeIf(r -> r[0].equals(pattern));
        DEEP_ROUTES.add(new String[]{pattern, page});
        return true;
    }

    @SuppressWarnings("unchecked")
    private static Map<String, Object> parseDeep(String url) {
        String raw = url == null ? "" : url.trim();
        Map<String, Object> query =
                (Map<String, Object>) splitUrl(raw).get("query");
        for (String[] route : DEEP_ROUTES) {
            Map<String, Object> params = matchDeep(route[0], raw);
            if (params != null)
                return map("مطابق", true, "matched", true,
                        "صفحة", route[1], "page", route[1],
                        "نمط", route[0], "pattern", route[0],
                        "معاملات", params,
                        "params", new LinkedHashMap<>(params),
                        "استعلام", query,
                        "query", new LinkedHashMap<>(query),
                        "رابط", raw, "url", raw);
        }
        return map("مطابق", false, "matched", false,
                "صفحة", "", "page", "", "نمط", "", "pattern", "",
                "معاملات", new LinkedHashMap<>(),
                "params", new LinkedHashMap<>(),
                "استعلام", query, "query", query,
                "رابط", raw, "url", raw);
    }

    public static Object parseDeepLink(Object... a) {
        need(a, 1, 1, "حلل_رابط_عميق");
        return parseDeep(text(a[0]));
    }

    @SuppressWarnings("unchecked")
    public static Object openDeepLink(Object... a) {
        need(a, 1, 1, "افتح_رابط_عميق");
        Map<String, Object> parsed = parseDeep(text(a[0]));
        if (!Boolean.TRUE.equals(parsed.get("مطابق"))) {
            SahlUI.toast("رابط عميق مش مطابق: " + parsed.get("رابط"));
            return false;
        }
        String page = text(parsed.get("صفحة"));
        Map<String, Object> merged = new LinkedHashMap<>(
                (Map<String, Object>) parsed.get("استعلام"));
        merged.putAll((Map<String, Object>) parsed.get("معاملات"));
        // تحويل أنواع حسب عرف_مسار لو معرف (رقم/منطقي من نص الرابط)
        Map<String, String> spec = SahlUI.navRouteSpec(page);
        if (spec != null) {
            for (Map.Entry<String, Object> e : merged.entrySet()) {
                String kind = spec.getOrDefault(e.getKey(), "")
                        .replace("؟", "").replace("?", "").trim();
                Object value = e.getValue();
                if (("رقم".equals(kind) || "number".equals(kind))
                        && value instanceof String) {
                    try {
                        double num = Double.parseDouble((String) value);
                        e.setValue(num == Math.floor(num)
                                ? (Object) (long) num : (Object) num);
                    } catch (NumberFormatException ignored) {}
                } else if (("منطقي".equals(kind)
                        || "boolean".equals(kind))
                        && value instanceof String) {
                    if ("صح".equals(value) || "true".equals(value))
                        e.setValue(true);
                    else if ("غلط".equals(value) || "false".equals(value))
                        e.setValue(false);
                }
            }
        }
        return SahlUI.navigateWith(page, merged);
    }

    /** رابط وارد من النظام: لو نمط معرف طابق بيفتح صفحته. */
    public static boolean handleIncomingDeepLink(String url) {
        if (url == null || DEEP_ROUTES.isEmpty()) return false;
        Map<String, Object> parsed = parseDeep(url);
        if (!Boolean.TRUE.equals(parsed.get("مطابق"))) return false;
        openDeepLink(url);
        return true;
    }

    public static Object buildDeepLink(Object... a) {
        need(a, 2, 2, "بني_رابط_عميق");
        String pattern = text(a[0]).trim();
        DeepSpec spec = parsePattern(pattern);
        if (!(a[1] instanceof Map))
            throw err("«بني_رابط_عميق» مستنية قاموس معاملات تاني قيمة");
        Map<String, Object> values = new LinkedHashMap<>();
        for (Map.Entry<?, ?> e : ((Map<?, ?>) a[1]).entrySet())
            values.put(text(e.getKey()), e.getValue());
        List<String> out = new ArrayList<>();
        Set<String> used = new HashSet<>();
        for (String[] segment : spec.segments) {
            if ("ثابت".equals(segment[0])) {
                out.add(percentEncode(segment[1]));
            } else if ("معامل".equals(segment[0])) {
                if (!values.containsKey(segment[1]))
                    throw err("معامل رابط عميق ناقص «" + segment[1]
                            + "» لبناء «" + pattern + "»");
                if (values.get(segment[1]) == null
                        || text(values.get(segment[1])).isEmpty())
                    throw err("معامل رابط عميق «" + segment[1]
                            + "» فاضي — المقطع الفاضي مش هيطابق "
                            + "النمط لما الرابط يفتح");
                used.add(segment[1]);
                out.add(percentEncode(text(values.get(segment[1]))));
            } else {
                used.add(segment[1]);
                String rest = text(values.get(segment[1]));
                if (!rest.isEmpty())
                    for (String p : rest.split("/"))
                        out.add(percentEncode(p));
            }
        }
        String base = spec.scheme.isEmpty() ? ""
                : spec.scheme + "://" + spec.host;
        String url = out.isEmpty() ? (base.isEmpty() ? "/" : base)
                : base + "/" + String.join("/", out);
        StringBuilder extra = new StringBuilder();
        for (Map.Entry<String, Object> e : values.entrySet()) {
            if (used.contains(e.getKey())) continue;
            extra.append(extra.length() == 0 ? "?" : "&")
                    .append(percentEncode(e.getKey())).append('=')
                    .append(percentEncode(text(e.getValue())));
        }
        return url + extra;
    }

    public static Object deepRoutes(Object... a) {
        need(a, 0, 0, "روابط_عميقة_معرفة");
        List<Object> out = new ArrayList<>();
        for (String[] route : DEEP_ROUTES)
            out.add(map("نمط", route[0], "pattern", route[0],
                    "صفحة", route[1], "page", route[1]));
        return out;
    }

    public static Object clearDeepRoutes(Object... a) {
        need(a, 0, 0, "امسح_روابط_عميقة");
        DEEP_ROUTES.clear();
        return true;
    }

    // ---------- نموذج عرض ----------
    static final class ViewModel {
        String name;
        Map<String, Object> initial = new LinkedHashMap<>();
        Map<String, SahlUI.State> states = new LinkedHashMap<>();
        Map<Long, Object> listeners = new LinkedHashMap<>();
        List<Object> disposeFns = new ArrayList<>();
        long nextId = 1;
    }
    private static final Map<String, ViewModel> VIEW_MODELS =
            new LinkedHashMap<>();

    private static SahlUI.State vmStateFor(final ViewModel vm, String key) {
        SahlUI.State state = vm.states.get(key);
        if (state == null) {
            state = new SahlUI.State(copyValue(vm.initial.get(key)));
            vm.states.put(key, state);
            final SahlUI.State held = state;
            state.derived.add(() -> notifyVm(vm, key, held.value));
        }
        return state;
    }

    private static Map<String, Object> vmSnapshotMap(ViewModel vm) {
        Map<String, Object> out = new LinkedHashMap<>();
        for (Map.Entry<String, SahlUI.State> e : vm.states.entrySet())
            out.put(e.getKey(), copyValue(e.getValue().value));
        return out;
    }

    private static void notifyVm(ViewModel vm, String key, Object value) {
        Map<String, Object> snapshot = vmSnapshotMap(vm);
        for (Object fn : new ArrayList<>(vm.listeners.values()))
            SahlRT.callFn(fn, key, value, snapshot);
    }

    private static ViewModel asVm(Object v, String name) {
        if (v instanceof ViewModel) return (ViewModel) v;
        if (v instanceof String && VIEW_MODELS.containsKey(v))
            return VIEW_MODELS.get(v);
        throw err("«" + name + "» مستنية نموذج عرض من نموذج_عرض(...)، "
                + "جالها «" + text(v) + "»");
    }

    private static ViewModel makeVm(String name, Map<String, Object> initial) {
        ViewModel vm = new ViewModel();
        vm.name = name;
        vm.initial = initial;
        for (String key : initial.keySet()) vmStateFor(vm, key);
        return vm;
    }

    /** نموذج_عرض(اسم، ابتدائي؟): مفرد بالاسم بيعدي التنقل. */
    public static Object viewModel(Object... a) {
        need(a, 1, 2, "نموذج_عرض");
        String name = text(a[0]).trim();
        if (name.isEmpty()) throw err("«نموذج_عرض» الاسم فاضي");
        ViewModel existing = VIEW_MODELS.get(name);
        if (existing != null) return existing;
        Map<String, Object> initial = new LinkedHashMap<>();
        if (a.length > 1 && a[1] != null) {
            if (!(a[1] instanceof Map))
                throw err("«نموذج_عرض» القيم الابتدائية قاموس: "
                        + "نموذج_عرض(\"سلة\"، {\"عدد\": 0})");
            for (Map.Entry<?, ?> e : ((Map<?, ?>) a[1]).entrySet())
                initial.put(text(e.getKey()), copyValue(e.getValue()));
        }
        ViewModel vm = makeVm(name, initial);
        VIEW_MODELS.put(name, vm);
        return vm;
    }

    public static Object vmState(Object... a) {
        need(a, 2, 2, "حالة_نموذج");
        return vmStateFor(asVm(a[0], "حالة_نموذج"), text(a[1]));
    }

    public static Object vmValue(Object... a) {
        need(a, 2, 3, "قيمة_نموذج");
        ViewModel vm = asVm(a[0], "قيمة_نموذج");
        String key = text(a[1]);
        if (!vm.states.containsKey(key) && a.length > 2) return a[2];
        return vmStateFor(vm, key).value;
    }

    public static Object vmSet(Object... a) {
        need(a, 3, 3, "عين_قيمة_نموذج");
        ViewModel vm = asVm(a[0], "عين_قيمة_نموذج");
        return SahlUI.setState(vmStateFor(vm, text(a[1])), a[2]);
    }

    public static Object vmUpdate(Object... a) {
        need(a, 2, 2, "حدث_نموذج");
        final ViewModel vm = asVm(a[0], "حدث_نموذج");
        if (!(a[1] instanceof Map))
            throw err("«حدث_نموذج» مستنية قاموس قيم");
        final Map<?, ?> values = (Map<?, ?>) a[1];
        batchState((SahlRT.SahlFn) args -> {
            for (Map.Entry<?, ?> e : values.entrySet())
                SahlUI.setState(vmStateFor(vm, text(e.getKey())),
                        e.getValue());
            return null;
        });
        return vmSnapshotMap(vm);
    }

    public static Object vmSnapshot(Object... a) {
        need(a, 1, 1, "لقطة_نموذج");
        return vmSnapshotMap(asVm(a[0], "لقطة_نموذج"));
    }

    public static Object vmReset(Object... a) {
        need(a, 1, 1, "صفر_نموذج");
        ViewModel vm = asVm(a[0], "صفر_نموذج");
        return vmUpdate(vm, copyValue(vm.initial));
    }

    public static Object vmOnChange(Object... a) {
        need(a, 2, 2, "عند_تغير_نموذج");
        ViewModel vm = asVm(a[0], "عند_تغير_نموذج");
        if (!callable(a[1]))
            throw err("«عند_تغير_نموذج» مستنية دالة");
        long id = vm.nextId++;
        vm.listeners.put(id, a[1]);
        return id;
    }

    public static Object vmOnDispose(Object... a) {
        need(a, 2, 2, "عند_مسح_نموذج");
        ViewModel vm = asVm(a[0], "عند_مسح_نموذج");
        if (!callable(a[1])) throw err("«عند_مسح_نموذج» مستنية دالة");
        vm.disposeFns.add(a[1]);
        return true;
    }

    public static Object vmDispose(Object... a) {
        need(a, 1, 1, "تخلص_نموذج");
        ViewModel vm = asVm(a[0], "تخلص_نموذج");
        for (Object fn : new ArrayList<>(vm.disposeFns))
            SahlRT.callFn(fn);
        vm.listeners.clear();
        if (!vm.name.isEmpty() && VIEW_MODELS.get(vm.name) == vm)
            VIEW_MODELS.remove(vm.name);
        return true;
    }

    public static Object listViewModels(Object... a) {
        need(a, 0, 0, "نماذج_عرض");
        List<Object> names = new ArrayList<>(VIEW_MODELS.keySet());
        Collections.sort(names, (x, y) ->
                String.valueOf(x).compareTo(String.valueOf(y)));
        return names;
    }

    /** حالة_بيانات(ابتدائي؟): نموذج وضع/بيانات/خطأ. */
    public static Object dataState(Object... a) {
        need(a, 0, 1, "حالة_بيانات");
        Map<String, Object> initial = new LinkedHashMap<>();
        initial.put("وضع", "خامل");
        initial.put("بيانات", a.length > 0 ? a[0] : null);
        initial.put("خطأ", "");
        return makeVm("", initial);
    }

    public static Object setLoading(Object... a) {
        need(a, 1, 2, "عين_تحميل");
        boolean loading = a.length < 2 || SahlRT.truthy(a[1]);
        return vmUpdate(asVm(a[0], "عين_تحميل"),
                map("وضع", loading ? "تحميل" : "خامل", "خطأ", ""));
    }

    public static Object setDataSuccess(Object... a) {
        need(a, 2, 2, "عين_نجاح_بيانات");
        return vmUpdate(asVm(a[0], "عين_نجاح_بيانات"),
                map("وضع", "نجاح", "بيانات", a[1], "خطأ", ""));
    }

    public static Object setDataError(Object... a) {
        need(a, 2, 2, "عين_خطأ_بيانات");
        return vmUpdate(asVm(a[0], "عين_خطأ_بيانات"),
                map("وضع", "خطأ", "خطأ", text(a[1])));
    }

    // ---------- حقن تبعيات ----------
    static final class DiEntry {
        Object factory; boolean singleton = true;
        Object instance; boolean ready;
        DiEntry override; boolean fromOverride;
    }
    static final class DiContainer {
        String name; DiContainer parent;
        Map<String, DiEntry> services = new LinkedHashMap<>();
        DiContainer(String name, DiContainer parent) {
            this.name = name; this.parent = parent;
        }
    }
    private static final DiContainer GLOBAL_DI =
            new DiContainer("عام", null);
    private static final List<String> RESOLVING = new ArrayList<>();

    public static Object diContainer(Object... a) {
        need(a, 0, 1, "حاوية_حقن");
        return new DiContainer(a.length > 0 ? text(a[0]) : "حاوية",
                null);
    }

    public static Object diScope(Object... a) {
        need(a, 1, 2, "نطاق_حقن");
        if (a[0] instanceof DiContainer)
            return new DiContainer(a.length > 1 ? text(a[1]) : "نطاق",
                    (DiContainer) a[0]);
        return new DiContainer(text(a[0]), GLOBAL_DI);
    }

    private static DiContainer splitContainer(Object[] a,
                                              List<Object> rest) {
        if (a.length > 0 && a[0] instanceof DiContainer) {
            for (int i = 1; i < a.length; i++) rest.add(a[i]);
            return (DiContainer) a[0];
        }
        Collections.addAll(rest, a);
        return GLOBAL_DI;
    }

    private static DiEntry findEntry(DiContainer container, String name,
                                     DiContainer[] ownerOut) {
        DiContainer cur = container;
        while (cur != null) {
            DiEntry entry = cur.services.get(name);
            if (entry != null) {
                if (ownerOut != null) ownerOut[0] = cur;
                return entry;
            }
            cur = cur.parent;
        }
        return null;
    }

    private static Object resolve(DiContainer container, String name) {
        DiContainer[] owner = new DiContainer[1];
        DiEntry entry = findEntry(container, name, owner);
        if (entry == null) {
            Set<String> known = new LinkedHashSet<>();
            DiContainer cur = container;
            while (cur != null) {
                known.addAll(cur.services.keySet());
                cur = cur.parent;
            }
            List<String> sorted = new ArrayList<>(known);
            Collections.sort(sorted);
            throw err("خدمة «" + name + "» مش مسجلة — المسجل: "
                    + (sorted.isEmpty() ? "مفيش خدمات مسجلة"
                            : String.join("، ", sorted)));
        }
        DiEntry effective = entry.override != null
                ? entry.override : entry;
        if (effective.singleton && effective.ready)
            return effective.instance;
        Object instance;
        if (callable(effective.factory)) {
            String key = System.identityHashCode(owner[0]) + ":" + name;
            if (RESOLVING.contains(key)) {
                List<String> chain = new ArrayList<>();
                for (String k : RESOLVING)
                    chain.add(k.substring(k.indexOf(':') + 1));
                chain.add(name);
                throw err("اعتماد دائري بين الخدمات: "
                        + String.join(" ← ", chain));
            }
            RESOLVING.add(key);
            try {
                instance = SahlRT.callFn(effective.factory, container);
            } finally {
                RESOLVING.remove(key);
            }
        } else {
            instance = effective.factory;
        }
        if (effective.singleton) {
            effective.instance = instance;
            effective.ready = true;
        }
        return instance;
    }

    private static boolean[] parseOpts(Object opts, String name) {
        boolean singleton = true, lazy = true;
        if (opts == null) {
            // افتراضي مفرد كسول
        } else if (opts instanceof Boolean) {
            singleton = (Boolean) opts;
        } else if (opts instanceof Map) {
            Map<?, ?> m = (Map<?, ?>) opts;
            Object s = m.containsKey("مفرد") ? m.get("مفرد")
                    : m.get("singleton");
            if (s != null) singleton = SahlRT.truthy(s);
            Object l = m.containsKey("كسول") ? m.get("كسول")
                    : m.get("lazy");
            if (l != null) lazy = SahlRT.truthy(l);
        } else {
            throw err("خيارات «" + name + "»: منطقي (مفرد؟) أو قاموس "
                    + "{\"مفرد\": صح، \"كسول\": صح}");
        }
        return new boolean[]{singleton, lazy};
    }

    public static Object registerService(Object... a) {
        List<Object> rest = new ArrayList<>();
        DiContainer container = splitContainer(a, rest);
        need(rest.toArray(), 2, 3, "سجل_خدمة");
        String name = text(rest.get(0)).trim();
        if (name.isEmpty()) throw err("اسم الخدمة ماينفعش يكون فاضي");
        boolean[] opts = parseOpts(rest.size() > 2 ? rest.get(2) : null,
                "سجل_خدمة");
        DiEntry entry = new DiEntry();
        entry.factory = rest.get(1);
        entry.singleton = opts[0];
        container.services.put(name, entry);
        if (opts[0] && !opts[1]) resolve(container, name);
        return true;
    }

    public static Object getService(Object... a) {
        List<Object> rest = new ArrayList<>();
        DiContainer container = splitContainer(a, rest);
        need(rest.toArray(), 1, 1, "احصل_خدمة");
        return resolve(container, text(rest.get(0)));
    }

    public static Object hasService(Object... a) {
        List<Object> rest = new ArrayList<>();
        DiContainer container = splitContainer(a, rest);
        need(rest.toArray(), 1, 1, "هل_خدمة");
        return findEntry(container, text(rest.get(0)), null) != null;
    }

    public static Object removeService(Object... a) {
        List<Object> rest = new ArrayList<>();
        DiContainer container = splitContainer(a, rest);
        need(rest.toArray(), 1, 1, "امسح_خدمة");
        return container.services.remove(text(rest.get(0))) != null;
    }

    public static Object clearServices(Object... a) {
        List<Object> rest = new ArrayList<>();
        DiContainer container = splitContainer(a, rest);
        need(rest.toArray(), 0, 0, "امسح_الخدمات");
        container.services.clear();
        return true;
    }

    public static Object listServices(Object... a) {
        List<Object> rest = new ArrayList<>();
        DiContainer container = splitContainer(a, rest);
        need(rest.toArray(), 0, 0, "خدمات_مسجلة");
        Set<String> names = new LinkedHashSet<>();
        DiContainer cur = container;
        while (cur != null) {
            names.addAll(cur.services.keySet());
            cur = cur.parent;
        }
        List<Object> sorted = new ArrayList<>(names);
        Collections.sort(sorted, (x, y) ->
                String.valueOf(x).compareTo(String.valueOf(y)));
        return sorted;
    }

    public static Object overrideService(Object... a) {
        List<Object> rest = new ArrayList<>();
        DiContainer container = splitContainer(a, rest);
        need(rest.toArray(), 2, 3, "بديل_خدمة");
        String name = text(rest.get(0)).trim();
        if (name.isEmpty()) throw err("اسم الخدمة ماينفعش يكون فاضي");
        boolean[] opts = parseOpts(rest.size() > 2 ? rest.get(2) : null,
                "بديل_خدمة");
        DiEntry entry = container.services.get(name);
        if (entry == null) {
            entry = new DiEntry();
            entry.fromOverride = true;
            container.services.put(name, entry);
        }
        DiEntry override = new DiEntry();
        override.factory = rest.get(1);
        override.singleton = opts[0];
        entry.override = override;
        return true;
    }

    public static Object restoreService(Object... a) {
        List<Object> rest = new ArrayList<>();
        DiContainer container = splitContainer(a, rest);
        need(rest.toArray(), 1, 1, "استعد_خدمة");
        String name = text(rest.get(0));
        DiEntry entry = container.services.get(name);
        if (entry == null || entry.override == null) return false;
        entry.override = null;
        if (entry.fromOverride) container.services.remove(name);
        return true;
    }

    // ---------- اختبار واجهة ----------
    private static final Map<String, Object> TEST_NODES =
            new LinkedHashMap<>();

    public static Object registerTestNode(Object... a) {
        need(a, 2, 2, "سجل_عنصر_اختبار");
        TEST_NODES.put(text(a[0]), a[1]);
        return true;
    }

    public static Object clearTestNodes(Object... a) {
        need(a, 0, 0, "امسح_عناصر_اختبار");
        TEST_NODES.clear();
        return true;
    }

    private static void collectNodes(View view, boolean ancestorVisible,
                                     List<Object> out) {
        if (view == null) return;
        boolean visible = ancestorVisible
                && view.getVisibility() == View.VISIBLE;
        String nodeText = view instanceof TextView
                ? text(((TextView) view).getText()) : "";
        String desc = view.getContentDescription() == null ? ""
                : String.valueOf(view.getContentDescription());
        String type = view.getClass().getSimpleName();
        out.add(map("اسم", desc.isEmpty() ? nodeText : desc,
                "name", desc.isEmpty() ? nodeText : desc,
                "نص", nodeText, "text", nodeText,
                "وصف", desc, "نوع", type, "type", type,
                "ظاهر", visible, "visible", visible,
                "مفعل", view.isEnabled(), "enabled", view.isEnabled(),
                "قابل_ضغط", view.isClickable(),
                "clickable", view.isClickable(),
                "عرض", (long) view.getWidth(),
                "width", (long) view.getWidth(),
                "ارتفاع", (long) view.getHeight(),
                "height", (long) view.getHeight(),
                "مصدر", "أندرويد", "source", "android",
                "__view", view));
        if (view instanceof ViewGroup) {
            ViewGroup group = (ViewGroup) view;
            for (int i = 0; i < group.getChildCount(); i++)
                collectNodes(group.getChildAt(i), visible, out);
        }
    }

    @SuppressWarnings("unchecked")
    private static List<Map<String, Object>> rawNodes() {
        List<Object> collected = new ArrayList<>();
        collectNodes(SahlUI.currentRoot(), true, collected);
        List<Map<String, Object>> nodes = new ArrayList<>();
        for (Object node : collected)
            nodes.add((Map<String, Object>) node);
        for (Map.Entry<String, Object> e : TEST_NODES.entrySet()) {
            Object target = e.getValue();
            nodes.add(map("اسم", e.getKey(), "name", e.getKey(),
                    "نص", target instanceof String
                            ? target : e.getKey(),
                    "text", target instanceof String
                            ? target : e.getKey(),
                    "وصف", e.getKey(), "نوع", "مسجل",
                    "type", "registered",
                    "ظاهر", true, "visible", true,
                    "مفعل", true, "enabled", true,
                    "قابل_ضغط", callable(target)
                            || target instanceof View,
                    "clickable", callable(target)
                            || target instanceof View,
                    "مصدر", "أندرويد", "source", "android",
                    "__target", target));
        }
        return nodes;
    }

    private static Map<String, Object> publicNode(
            Map<String, Object> node) {
        Map<String, Object> out = new LinkedHashMap<>(node);
        out.remove("__view");
        out.remove("__target");
        return out;
    }

    public static Object uiNodes(Object... a) {
        need(a, 0, 0, "عناصر_واجهة");
        List<Object> out = new ArrayList<>();
        for (Map<String, Object> node : rawNodes())
            out.add(publicNode(node));
        return out;
    }

    public static Object uiTree(Object... a) {
        need(a, 0, 0, "شجرة_واجهة");
        String page = text(SahlUI.currentPageName());
        return map("صفحة", page, "page", page,
                "عناصر", uiNodes(), "nodes", uiNodes(),
                "مصدر", "أندرويد", "source", "android");
    }

    private static Map<String, Object> findRaw(String query) {
        String q = query == null ? "" : query.trim();
        List<Map<String, Object>> nodes = rawNodes();
        for (Map<String, Object> node : nodes)
            if (q.equals(node.get("اسم")) || q.equals(node.get("نص"))
                    || q.equals(node.get("وصف")))
                return node;
        if (!q.isEmpty())
            for (Map<String, Object> node : nodes)
                if (text(node.get("نص")).contains(q)
                        || text(node.get("وصف")).contains(q))
                    return node;
        return null;
    }

    public static Object findUiNode(Object... a) {
        need(a, 1, 1, "ابحث_عنصر_واجهة");
        Map<String, Object> node = findRaw(text(a[0]));
        return node == null ? null : publicNode(node);
    }

    private static Map<String, Object> assertRaw(Object query, String name) {
        Map<String, Object> node = findRaw(text(query));
        if (node == null) {
            List<String> known = new ArrayList<>();
            for (Map<String, Object> n : rawNodes()) {
                String label = text(n.get("اسم"));
                if (!label.isEmpty() && known.size() < 12)
                    known.add(label);
            }
            throw err("تأكد فشل في «" + name + "»: مفيش عنصر «"
                    + text(query) + "» — الموجود: "
                    + (known.isEmpty() ? "مفيش عناصر"
                            : String.join("، ", known)));
        }
        return node;
    }

    public static Object assertUiNode(Object... a) {
        need(a, 1, 1, "تأكد_عنصر_موجود");
        assertRaw(a[0], "تأكد_عنصر_موجود");
        return true;
    }

    public static Object assertUiText(Object... a) {
        need(a, 1, 1, "تأكد_نص_واجهة");
        assertRaw(a[0], "تأكد_نص_واجهة");
        return true;
    }

    public static Object clickUiNode(Object... a) {
        need(a, 1, 1, "اضغط_عنصر_واجهة");
        Map<String, Object> node = findRaw(text(a[0]));
        if (node == null) return false;
        Object target = node.get("__target");
        if (callable(target)) {
            SahlRT.callFn(target);
            return true;
        }
        View view = target instanceof View ? (View) target
                : node.get("__view") instanceof View
                ? (View) node.get("__view") : null;
        while (view != null) {
            if (view.isClickable() && view.isEnabled())
                return view.performClick();
            view = view.getParent() instanceof View
                    ? (View) view.getParent() : null;
        }
        return false;
    }

    public static Object assertPage(Object... a) {
        need(a, 1, 1, "تأكد_صفحة");
        String current = text(SahlUI.currentPageName());
        if (!current.equals(text(a[0])))
            throw err("تأكد فشل في «تأكد_صفحة»: الصفحة الحالية «"
                    + current + "» مش «" + text(a[0]) + "»");
        return true;
    }

    public static Object testSnapshot(Object... a) {
        need(a, 0, 0, "لقطة_اختبار");
        String page = text(SahlUI.currentPageName());
        return map("صفحة", page, "page", page,
                "عمق_تنقل", SahlUI.navDepth(),
                "nav_depth", SahlUI.navDepth(),
                "معاملات", SahlUI.navArgs(), "args", SahlUI.navArgs(),
                "عناصر", uiNodes(), "nodes", uiNodes(),
                "مصدر", "أندرويد", "source", "android");
    }
}
