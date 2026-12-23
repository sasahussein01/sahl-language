package com.sahl.runtime;

import java.io.BufferedReader;
import java.io.ByteArrayOutputStream;
import java.io.EOFException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.Socket;
import java.net.URI;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Base64;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.TimeUnit;
import javax.net.ssl.SSLParameters;
import javax.net.ssl.SSLSocket;
import javax.net.ssl.SSLSocketFactory;

/**
 * SahlAI — عميل ذكاء اصطناعي OpenAI-compatible + عميل WebSocket.
 * نفس دلالات المفسر (sahl_lang/ai_network.py) بالظبط:
 *
 * - مفتاح API مايتكتبش في الكود ولا الإعدادات أبداً: بييجي من
 *   التخزين الآمن (احفظ_آمن، AES-GCM بمفتاح AndroidKeyStore) أو
 *   متغير بيئة (System.getenv — على أندرويد غالباً فاضي، فالطريق
 *   العملي في APK هو التخزين الآمن).
 * - قاموس الإعدادات الراجع مفيهوش المفتاح، فيه «مفتاح_موجود» بس.
 * - الرابط الأساسي https، ما عدا localhost للتجربة المحلية
 *   (ملحوظة: أندرويد ممكن يمنع http الصريح حسب إعدادات الشبكة).
 * - محادثة_ذكاء حاجبة بس بتشتغل في خيط عامل وبتنتظره (زي طلب_ويب)،
 *   فاستخدمها جوه خلفية(...) عشان الواجهة ماتجمدش. دالة أجزاء
 *   التدفق ودوال رد مقبس الويب بتتنادى على خيط عامل، مش خيط الواجهة.
 * - gRPC مش مدعوم: شوف docs/ai-network.md للسبب والبدائل.
 */
public final class SahlAI {
    private SahlAI() {}

    private static final String DEFAULT_BASE = "https://api.openai.com/v1";
    private static final String DEFAULT_SECURE_KEY = "sahl_ai_api_key";
    private static final String DEFAULT_ENV = "SAHL_AI_API_KEY";
    private static final Set<Integer> RETRY_STATUS = new HashSet<>(
            Arrays.asList(408, 409, 425, 429, 500, 502, 503, 504));
    private static final Set<String> FORBIDDEN = new HashSet<>(Arrays.asList(
            "مفتاح", "مفتاح_واجهة", "مفتاح_الواجهة", "api_key", "apikey",
            "key", "authorization", "token", "رمز_الوصول"));
    private static final SecureRandom RANDOM = new SecureRandom();

    // ---------- مساعدات ----------
    private static void need(Object[] a, int lo, int hi, String name) {
        if (a.length < lo || a.length > hi) {
            String want = lo == hi ? String.valueOf(lo)
                    : "من " + lo + " لـ " + hi;
            throw new RuntimeException("الدالة «" + name + "» بتاخد "
                    + want + " قيمة، جالها " + a.length);
        }
    }

    private static Object pick(Map<?, ?> map, String... keys) {
        for (String k : keys) if (map.containsKey(k)) return map.get(k);
        return null;
    }

    private static boolean isLocalHost(String host) {
        return host != null && (host.equalsIgnoreCase("localhost")
                || host.equals("127.0.0.1") || host.equals("::1"));
    }

    private static double numField(Map<String, Object> cfg, String key,
                                   double lo, double hi) {
        Object v = cfg.get(key);
        if (v == null) return Double.NaN;
        if (!(v instanceof Number))
            throw new RuntimeException(
                    "إعداد الذكاء «" + key + "» لازم يكون رقم");
        double d = ((Number) v).doubleValue();
        if (d < lo || d > hi)
            throw new RuntimeException("إعداد الذكاء «" + key
                    + "» لازم يكون من " + lo + " لـ " + hi + "، جاله " + d);
        return d;
    }

    private static String redact(String text, String key) {
        if (text == null) return "";
        return key == null || key.isEmpty() ? text
                : text.replace(key, "***");
    }

    // ---------- الإعدادات ----------
    private static final String[][] ALIASES = {
        {"مزود", "provider"}, {"provider", "provider"},
        {"رابط_أساسي", "base_url"}, {"رابط_اساسي", "base_url"},
        {"base_url", "base_url"}, {"base", "base_url"},
        {"url", "base_url"},
        {"نموذج", "model"}, {"model", "model"},
        {"مفتاح_آمن", "secure_key"}, {"اسم_المفتاح_الآمن", "secure_key"},
        {"secure_key", "secure_key"},
        {"متغير_بيئة", "env_var"}, {"متغير_البيئة", "env_var"},
        {"env_var", "env_var"}, {"env", "env_var"},
        {"حرارة", "temperature"}, {"temperature", "temperature"},
        {"حد_رموز", "max_tokens"}, {"max_tokens", "max_tokens"},
        {"محاولات", "retries"}, {"retries", "retries"},
        {"مهلة", "timeout"}, {"timeout", "timeout"},
        {"تأخير_ابتدائي", "retry_delay"}, {"retry_delay", "retry_delay"},
        {"بدون_مفتاح", "allow_no_key"}, {"allow_no_key", "allow_no_key"},
        {"ترويسات", "headers"}, {"headers", "headers"},
        {"خيارات_اضافية", "extra"}, {"خيارات_إضافية", "extra"},
        {"extra", "extra"},
        {"مفتاح_موجود", "_skip"}, {"key_present", "_skip"},
        {"نقطة_المحادثة", "_skip"}, {"endpoint", "_skip"},
    };

    private static Map<String, Object> normalize(Object raw) {
        Map<?, ?> input;
        if (raw == null) input = new LinkedHashMap<>();
        else if (raw instanceof Map) input = (Map<?, ?>) raw;
        else throw new RuntimeException(
                "اعداد_ذكاء بتاخد قاموس إعدادات: اعداد_ذكاء({\"رابط_أساسي\": "
                + "\"...\"، \"نموذج\": \"...\"})");
        Map<String, Object> cfg = new LinkedHashMap<>();
        for (Map.Entry<?, ?> e : input.entrySet()) {
            String key = String.valueOf(e.getKey());
            if (FORBIDDEN.contains(key))
                throw new RuntimeException(
                        "ممنوع تحط مفتاح API في الكود أو الإعدادات — احفظه بـ "
                        + "احفظ_آمن(\"sahl_ai_api_key\"، المفتاح) أو حطه في "
                        + "متغير بيئة، واعداد_ذكاء هياخده من هناك");
            String canon = null;
            for (String[] row : ALIASES)
                if (row[0].equals(key)) { canon = row[1]; break; }
            if (canon == null)
                throw new RuntimeException("إعداد ذكاء مش معروف «" + key
                        + "» — المتاح: مزود، رابط_أساسي، نموذج، مفتاح_آمن، "
                        + "متغير_بيئة، حرارة، حد_رموز، محاولات، مهلة، "
                        + "تأخير_ابتدائي، بدون_مفتاح، ترويسات، خيارات_اضافية");
            if (!canon.equals("_skip") && !cfg.containsKey(canon))
                cfg.put(canon, e.getValue());
        }

        Object providerObj = cfg.get("provider");
        String provider = providerObj == null ? "openai-compatible"
                : String.valueOf(providerObj).trim();
        if (!provider.equals("openai-compatible")
                && !provider.equals("openai")
                && !provider.equals("متوافق_مع_اوبن_اي")
                && !provider.equals("متوافق"))
            throw new RuntimeException("مزود ذكاء مش مدعوم «" + provider
                    + "» — المدعوم دلوقتي «openai-compatible» بس (أي مزود "
                    + "بيقدم /chat/completions بنفس شكل OpenAI)");
        provider = "openai-compatible";

        Object baseObj = cfg.get("base_url");
        if (baseObj == null) baseObj = System.getenv("SAHL_AI_BASE_URL");
        if (baseObj == null) baseObj = DEFAULT_BASE;
        if (!(baseObj instanceof String))
            throw new RuntimeException(
                    "إعداد الذكاء «رابط_أساسي» لازم يكون نص");
        String base = ((String) baseObj).trim();
        URI uri;
        try { uri = new URI(base); }
        catch (Exception ex) {
            throw new RuntimeException("رابط أساسي غلط «" + base
                    + "» — لازم يبدأ بـ https://");
        }
        if (uri.getScheme() == null || uri.getHost() == null
                || !(uri.getScheme().equals("http")
                     || uri.getScheme().equals("https")))
            throw new RuntimeException("رابط أساسي غلط «" + base
                    + "» — لازم يبدأ بـ https://");
        if (uri.getUserInfo() != null)
            throw new RuntimeException(
                    "الرابط الأساسي ماينفعش يكون فيه اسم مستخدم أو كلمة سر — "
                    + "المفتاح بييجي من التخزين الآمن أو متغير بيئة بس");
        if (uri.getQuery() != null || uri.getFragment() != null)
            throw new RuntimeException(
                    "الرابط الأساسي ماينفعش يكون فيه استعلام أو جزء (#) — "
                    + "حط رابط المزود بس زي https://api.openai.com/v1");
        if (uri.getScheme().equals("http") && !isLocalHost(uri.getHost()))
            throw new RuntimeException(
                    "الرابط الأساسي لازم https عشان المفتاح مايمشيش مكشوف — "
                    + "http مسموح لـ localhost بس للتجربة المحلية");
        while (base.endsWith("/")) base = base.substring(0, base.length() - 1);

        Object modelObj = cfg.get("model");
        if (modelObj == null) modelObj = System.getenv("SAHL_AI_MODEL");
        if (modelObj == null) modelObj = "";
        if (!(modelObj instanceof String))
            throw new RuntimeException("إعداد الذكاء «نموذج» لازم يكون نص");
        String model = ((String) modelObj).trim();

        String secureKey = cfg.get("secure_key") == null
                ? DEFAULT_SECURE_KEY
                : String.valueOf(cfg.get("secure_key")).trim();
        if (secureKey.isEmpty())
            throw new RuntimeException(
                    "إعداد الذكاء «مفتاح_آمن» لازم يكون اسم نصي");
        String envVar = cfg.get("env_var") == null ? DEFAULT_ENV
                : String.valueOf(cfg.get("env_var"));
        if (!envVar.matches("[A-Za-z_][A-Za-z0-9_]*"))
            throw new RuntimeException("اسم متغير بيئة غلط «" + envVar
                    + "» — حروف وأرقام و_ بس");

        Map<String, Object> headers = new LinkedHashMap<>();
        Object headersObj = cfg.get("headers");
        if (headersObj != null) {
            if (!(headersObj instanceof Map))
                throw new RuntimeException(
                        "إعداد الذكاء «ترويسات» لازم يكون قاموس");
            for (Map.Entry<?, ?> e : ((Map<?, ?>) headersObj).entrySet()) {
                String k = String.valueOf(e.getKey());
                String lower = k.toLowerCase(Locale.ROOT);
                if (lower.equals("authorization") || lower.equals("api-key")
                        || lower.equals("x-api-key"))
                    throw new RuntimeException(
                            "ممنوع تحط ترويسة Authorization بنفسك — المفتاح "
                            + "بييجي من التخزين الآمن أو متغير بيئة "
                            + "وبيتحط تلقائياً");
                headers.put(k, String.valueOf(e.getValue()));
            }
        }
        Map<String, Object> extra = new LinkedHashMap<>();
        Object extraObj = cfg.get("extra");
        if (extraObj != null) {
            if (!(extraObj instanceof Map))
                throw new RuntimeException(
                        "إعداد الذكاء «خيارات_اضافية» لازم يكون قاموس");
            for (Map.Entry<?, ?> e : ((Map<?, ?>) extraObj).entrySet()) {
                String k = String.valueOf(e.getKey());
                if (k.equals("model") || k.equals("messages")
                        || k.equals("stream"))
                    throw new RuntimeException(
                            "خيارات_اضافية ماينفعش تغير «" + k + "» — دي "
                            + "بتتظبط من الإعدادات والرسائل نفسها");
                extra.put(k, e.getValue());
            }
        }

        double temperature = numField(cfg, "temperature", 0, 2);
        double maxTokens = numField(cfg, "max_tokens", 1, 1000000);
        double retries = numField(cfg, "retries", 0, 5);
        double timeout = numField(cfg, "timeout", 1, 300);
        double retryDelay = numField(cfg, "retry_delay", 0, 30);

        String endpoint = base.endsWith("/chat/completions") ? base
                : base + "/chat/completions";
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("مزود", provider); out.put("provider", provider);
        out.put("رابط_أساسي", base); out.put("base_url", base);
        out.put("نقطة_المحادثة", endpoint); out.put("endpoint", endpoint);
        out.put("نموذج", model); out.put("model", model);
        out.put("مفتاح_آمن", secureKey); out.put("secure_key", secureKey);
        out.put("متغير_بيئة", envVar); out.put("env_var", envVar);
        long r = Double.isNaN(retries) ? 2 : (long) retries;
        out.put("محاولات", r); out.put("retries", r);
        double t = Double.isNaN(timeout) ? 30 : timeout;
        out.put("مهلة", t == Math.floor(t) ? (Object) (long) t : t);
        out.put("timeout", out.get("مهلة"));
        double d = Double.isNaN(retryDelay) ? 0.5 : retryDelay;
        out.put("تأخير_ابتدائي", d); out.put("retry_delay", d);
        boolean allowNoKey = SahlRT.truthy(cfg.get("allow_no_key"));
        out.put("بدون_مفتاح", allowNoKey);
        out.put("allow_no_key", allowNoKey);
        out.put("ترويسات", headers); out.put("headers", headers);
        out.put("خيارات_اضافية", extra); out.put("extra", extra);
        if (!Double.isNaN(temperature)) {
            out.put("حرارة", temperature);
            out.put("temperature", temperature);
        }
        if (!Double.isNaN(maxTokens)) {
            out.put("حد_رموز", (long) maxTokens);
            out.put("max_tokens", (long) maxTokens);
        }
        boolean present = resolveKey(out) != null;
        out.put("مفتاح_موجود", present);
        out.put("key_present", present);
        return out;
    }

    private static String resolveKey(Map<String, Object> cfg) {
        try {
            Object value = SahlSecure.load(cfg.get("secure_key"), "");
            if (value instanceof String
                    && !((String) value).trim().isEmpty())
                return ((String) value).trim();
        } catch (RuntimeException ignored) {
            // التطبيق مش شغال/مفيش قيمة: جرّب متغير البيئة
        }
        String value = System.getenv(String.valueOf(cfg.get("env_var")));
        return value != null && !value.trim().isEmpty()
                ? value.trim() : null;
    }

    /** اعداد_ذكاء(قاموس?): إعدادات مطبعة من غير المفتاح نفسه. */
    public static Object aiConfig(Object... a) {
        need(a, 0, 1, "اعداد_ذكاء");
        return normalize(a.length > 0 ? a[0] : null);
    }

    /** هل_ذكاء_جاهز(اعداد?): فيه نموذج ومفتاح محفوظ؟ */
    public static Object aiReady(Object... a) {
        need(a, 0, 1, "هل_ذكاء_جاهز");
        Map<String, Object> cfg = normalize(a.length > 0 ? a[0] : null);
        return !String.valueOf(cfg.get("model")).isEmpty()
                && (Boolean.TRUE.equals(cfg.get("key_present"))
                    || Boolean.TRUE.equals(cfg.get("allow_no_key")));
    }

    // ---------- الرسائل والطلب ----------
    private static List<Object> normalizeMessages(Object messages) {
        List<Object> list = new ArrayList<>();
        if (messages instanceof String) list.add(messages);
        else if (messages instanceof List) list.addAll((List<?>) messages);
        if (list.isEmpty())
            throw new RuntimeException(
                    "رسائل الذكاء لازم تكون نص أو قائمة رسائل: "
                    + "[{\"دور\": \"user\"، \"محتوى\": \"أهلا\"}]");
        List<Object> out = new ArrayList<>();
        for (int i = 0; i < list.size(); i++) {
            Object msg = list.get(i);
            Map<String, Object> item = new LinkedHashMap<>();
            if (msg instanceof String) {
                item.put("role", "user");
                item.put("content", msg);
                out.add(item);
                continue;
            }
            if (!(msg instanceof Map))
                throw new RuntimeException("رسالة الذكاء رقم " + (i + 1)
                        + " لازم تكون قاموس دور/محتوى");
            Map<?, ?> map = (Map<?, ?>) msg;
            Object roleObj = pick(map, "role", "دور");
            String role = roleObj == null ? "user"
                    : String.valueOf(roleObj);
            if (role.equals("نظام")) role = "system";
            else if (role.equals("مستخدم")) role = "user";
            else if (role.equals("مساعد")) role = "assistant";
            else if (role.equals("أداة") || role.equals("اداة"))
                role = "tool";
            if (!role.equals("system") && !role.equals("user")
                    && !role.equals("assistant") && !role.equals("tool"))
                throw new RuntimeException("دور رسالة مش معروف «" + role
                        + "» — المتاح: system/user/assistant/tool "
                        + "(أو نظام/مستخدم/مساعد)");
            Object content = pick(map, "content", "محتوى", "نص");
            if (!(content instanceof String))
                throw new RuntimeException("محتوى رسالة الذكاء رقم "
                        + (i + 1) + " لازم يكون نص");
            item.put("role", role);
            item.put("content", content);
            Object name = pick(map, "name", "اسم");
            if (name != null) item.put("name", String.valueOf(name));
            out.add(item);
        }
        return out;
    }

    private static final class Prepared {
        Map<String, Object> cfg;
        String key;
        List<Object> messages;
    }

    private static Prepared prepare(Object rawConfig, Object messages) {
        Prepared p = new Prepared();
        p.cfg = normalize(rawConfig);
        if (String.valueOf(p.cfg.get("model")).isEmpty())
            throw new RuntimeException(
                    "إعداد الذكاء ناقص «نموذج» — حط اسم النموذج عند مزودك "
                    + "في الإعدادات أو في متغير بيئة SAHL_AI_MODEL");
        p.key = resolveKey(p.cfg);
        if (p.key == null
                && !Boolean.TRUE.equals(p.cfg.get("allow_no_key")))
            throw new RuntimeException(
                    "مفيش مفتاح API: احفظه بـ احفظ_آمن(\""
                    + p.cfg.get("secure_key") + "\"، المفتاح) أو حطه في "
                    + "متغير بيئة " + p.cfg.get("env_var")
                    + " — المفتاح مايتكتبش في الكود أبداً. لخادم محلي من "
                    + "غير مفتاح حط \"بدون_مفتاح\": صح");
        p.messages = normalizeMessages(messages);
        return p;
    }

    private static Map<String, Object> payload(Prepared p, boolean stream) {
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("model", p.cfg.get("model"));
        body.put("messages", p.messages);
        body.put("stream", stream);
        if (p.cfg.containsKey("temperature"))
            body.put("temperature", p.cfg.get("temperature"));
        if (p.cfg.containsKey("max_tokens"))
            body.put("max_tokens", p.cfg.get("max_tokens"));
        if (stream) {
            Map<String, Object> opts = new LinkedHashMap<>();
            opts.put("include_usage", true);
            body.put("stream_options", opts);
        }
        body.putAll((Map<String, Object>) p.cfg.get("extra"));
        return body;
    }

    private static HttpURLConnection connect(Prepared p, boolean stream)
            throws Exception {
        HttpURLConnection conn = (HttpURLConnection) new URL(
                String.valueOf(p.cfg.get("endpoint"))).openConnection();
        int timeoutMs = (int) (((Number) p.cfg.get("timeout"))
                .doubleValue() * 1000);
        conn.setRequestMethod("POST");
        conn.setConnectTimeout(timeoutMs);
        conn.setReadTimeout(timeoutMs);
        conn.setRequestProperty("Content-Type", "application/json");
        conn.setRequestProperty("Accept",
                "application/json, text/event-stream");
        conn.setRequestProperty("User-Agent", "Sahl/1.0");
        for (Map.Entry<?, ?> e
                : ((Map<?, ?>) p.cfg.get("headers")).entrySet())
            conn.setRequestProperty(String.valueOf(e.getKey()),
                    String.valueOf(e.getValue()));
        if (p.key != null)
            conn.setRequestProperty("Authorization", "Bearer " + p.key);
        SahlSecure.applyPinning(conn);
        byte[] data = ((String) SahlStd.jsonStringify(payload(p, stream)))
                .getBytes(StandardCharsets.UTF_8);
        conn.setDoOutput(true);
        try (OutputStream os = conn.getOutputStream()) {
            os.write(data);
        }
        return conn;
    }

    private static String readAll(InputStream in) throws Exception {
        if (in == null) return "";
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        byte[] buf = new byte[8192];
        int n;
        while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
        in.close();
        return new String(out.toByteArray(), StandardCharsets.UTF_8);
    }

    private static RuntimeException errorFromBody(int status, String raw,
                                                  String key) {
        String detail = "";
        String code = "";
        try {
            Object parsed = SahlStd.jsonParse(raw);
            if (parsed instanceof Map) {
                Object err = ((Map<?, ?>) parsed).get("error");
                if (err instanceof Map) {
                    Object m = ((Map<?, ?>) err).get("message");
                    detail = m == null ? "" : String.valueOf(m);
                    Object c = ((Map<?, ?>) err).get("code");
                    if (c == null) c = ((Map<?, ?>) err).get("type");
                    code = c == null ? "" : String.valueOf(c);
                } else if (err != null) detail = String.valueOf(err);
            }
        } catch (RuntimeException ignored) {
            detail = raw.trim();
            if (detail.length() > 300) detail = detail.substring(0, 300);
        }
        detail = redact(detail, key);
        String hint = "";
        if (status == 401 || status == 403)
            hint = " — راجع إن المفتاح المحفوظ صح ولسه شغال";
        else if (status == 404)
            hint = " — راجع الرابط الأساسي واسم النموذج";
        else if (status == 429)
            hint = " — المزود بيقول استنى شوية (حد معدل/رصيد)";
        StringBuilder msg = new StringBuilder("طلب الذكاء فشل بحالة ")
                .append(status);
        if (!code.isEmpty()) msg.append(" (").append(code).append(")");
        if (!detail.isEmpty()) msg.append(": ").append(detail);
        return new RuntimeException(msg.append(hint).toString());
    }

    private static void sleepBackoff(Map<String, Object> cfg, int attempt,
                                     String retryAfter) {
        double delay = ((Number) cfg.get("retry_delay")).doubleValue()
                * Math.pow(2, attempt);
        if (retryAfter != null) {
            try {
                delay = Math.max(delay,
                        Math.min(Double.parseDouble(retryAfter), 30.0));
            } catch (NumberFormatException ignored) { }
        }
        if (delay > 0) {
            try { Thread.sleep((long) (delay * 1000)); }
            catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                throw new RuntimeException("طلب الذكاء اتقطع");
            }
        }
    }

    private static String contentText(Object content) {
        if (content instanceof String) return (String) content;
        if (content instanceof List) {
            StringBuilder sb = new StringBuilder();
            for (Object part : (List<?>) content) {
                if (part instanceof Map) {
                    Object type = ((Map<?, ?>) part).get("type");
                    if (type == null || type.equals("text")
                            || type.equals("output_text")) {
                        Object text = ((Map<?, ?>) part).get("text");
                        if (text != null) sb.append(text);
                    }
                } else if (part != null) sb.append(part);
            }
            return sb.toString();
        }
        return content == null ? "" : String.valueOf(content);
    }

    private static Map<String, Object> usageDict(Object usage) {
        Map<?, ?> map = usage instanceof Map
                ? (Map<?, ?>) usage : new LinkedHashMap<>();
        long prompt = longOf(pick(map, "prompt_tokens", "input_tokens"));
        long completion = longOf(
                pick(map, "completion_tokens", "output_tokens"));
        long total = longOf(map.get("total_tokens"));
        if (total == 0) total = prompt + completion;
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("رموز_الادخال", prompt); out.put("prompt_tokens", prompt);
        out.put("رموز_الاخراج", completion);
        out.put("completion_tokens", completion);
        out.put("رموز_كلية", total); out.put("total_tokens", total);
        return out;
    }

    private static long longOf(Object v) {
        return v instanceof Number ? ((Number) v).longValue() : 0;
    }

    private static Map<String, Object> resultDict(
            String text, String model, String finish, Object usage,
            String id, List<Object> chunks, Object toolCalls) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("نص", text); out.put("text", text);
        out.put("نموذج", model); out.put("model", model);
        out.put("سبب_الانتهاء", finish);
        out.put("finish_reason", finish);
        out.put("استخدام", usageDict(usage));
        out.put("usage", usageDict(usage));
        out.put("معرف", id); out.put("id", id);
        if (chunks != null) {
            out.put("أجزاء", chunks); out.put("chunks", chunks);
        }
        if (toolCalls != null) {
            out.put("نداءات_أدوات", toolCalls);
            out.put("tool_calls", toolCalls);
        }
        return out;
    }

    private static Map<String, Object> parseCompletion(
            String raw, Prepared p) {
        Object parsed;
        try { parsed = SahlStd.jsonParse(raw); }
        catch (RuntimeException e) {
            String snippet = raw.trim();
            if (snippet.length() > 200) snippet = snippet.substring(0, 200);
            throw new RuntimeException("رد مزود الذكاء مش JSON سليم: "
                    + redact(snippet, p.key));
        }
        if (!(parsed instanceof Map)
                || !(((Map<?, ?>) parsed).get("choices") instanceof List)
                || ((List<?>) ((Map<?, ?>) parsed).get("choices")).isEmpty()) {
            if (parsed instanceof Map
                    && ((Map<?, ?>) parsed).get("error") != null)
                throw errorFromBody(200, raw, p.key);
            throw new RuntimeException(
                    "رد مزود الذكاء مفيهوش choices — اتأكد إن المزود "
                    + "متوافق مع OpenAI");
        }
        Map<?, ?> root = (Map<?, ?>) parsed;
        Map<?, ?> choice = (Map<?, ?>) ((List<?>) root.get("choices"))
                .get(0);
        Object messageObj = choice.get("message");
        if (messageObj == null) messageObj = choice.get("delta");
        Map<?, ?> message = messageObj instanceof Map
                ? (Map<?, ?>) messageObj : new LinkedHashMap<>();
        Object model = root.get("model");
        Object finish = choice.get("finish_reason");
        Object id = root.get("id");
        return resultDict(contentText(message.get("content")),
                model == null ? String.valueOf(p.cfg.get("model"))
                        : String.valueOf(model),
                finish == null ? "" : String.valueOf(finish),
                root.get("usage"),
                id == null ? "" : String.valueOf(id),
                null, message.get("tool_calls"));
    }

    private static Object runBlocking(final java.util.concurrent.Callable<Object> work,
                                      Map<String, Object> cfg) {
        final Object[] result = new Object[1];
        final RuntimeException[] failure = new RuntimeException[1];
        Thread worker = new Thread(() -> {
            try { result[0] = work.call(); }
            catch (RuntimeException e) { failure[0] = e; }
            catch (Exception e) {
                failure[0] = new RuntimeException(String.valueOf(
                        e.getMessage()));
            }
        }, "sahl-ai");
        worker.setDaemon(true);
        worker.start();
        long retries = ((Number) cfg.get("retries")).longValue();
        double timeout = ((Number) cfg.get("timeout")).doubleValue();
        double delay = ((Number) cfg.get("retry_delay")).doubleValue();
        long joinMs = (long) (((retries + 1) * timeout
                + delay * Math.pow(2, retries + 1) + 10) * 1000);
        try { worker.join(joinMs); }
        catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new RuntimeException("طلب الذكاء اتقطع");
        }
        if (worker.isAlive())
            throw new RuntimeException(
                    "طلب الذكاء خد وقت أطول من المهلة واتوقف انتظاره");
        if (failure[0] != null) throw failure[0];
        return result[0];
    }

    /** محادثة_ذكاء(اعداد، رسائل) أو محادثة_ذكاء(رسائل). */
    public static Object aiChat(Object... a) {
        need(a, 1, 2, "محادثة_ذكاء");
        final Prepared p = a.length == 2 ? prepare(a[0], a[1])
                : prepare(null, a[0]);
        return runBlocking(() -> {
            int retries = ((Number) p.cfg.get("retries")).intValue();
            RuntimeException last = null;
            for (int attempt = 0; attempt <= retries; attempt++) {
                HttpURLConnection conn = null;
                try {
                    conn = connect(p, false);
                    int status = conn.getResponseCode();
                    String raw = readAll(status >= 400
                            ? conn.getErrorStream()
                            : conn.getInputStream());
                    if (status >= 200 && status < 300)
                        return parseCompletion(raw, p);
                    last = errorFromBody(status, raw, p.key);
                    if (!RETRY_STATUS.contains(status)
                            || attempt >= retries) throw last;
                    sleepBackoff(p.cfg, attempt,
                            conn.getHeaderField("Retry-After"));
                } catch (RuntimeException e) {
                    throw e;
                } catch (Exception e) {
                    last = new RuntimeException(
                            "مش قادر أوصل لمزود الذكاء «"
                            + p.cfg.get("base_url") + "»: "
                            + redact(e.getMessage(), p.key));
                    if (attempt >= retries) throw last;
                    sleepBackoff(p.cfg, attempt, null);
                } finally {
                    if (conn != null) conn.disconnect();
                }
            }
            throw last;
        }, p.cfg);
    }

    /** محادثة_ذكاء_متدفقة(اعداد، رسائل، دالة(جزء)?) — SSE. */
    public static Object aiChatStream(Object... a) {
        need(a, 2, 3, "محادثة_ذكاء_متدفقة");
        final Prepared p = prepare(a[0], a[1]);
        final Object callback = a.length > 2 ? a[2] : null;
        return runBlocking(() -> {
            int retries = ((Number) p.cfg.get("retries")).intValue();
            for (int attempt = 0; attempt <= retries; attempt++) {
                HttpURLConnection conn = null;
                try {
                    conn = connect(p, true);
                    int status = conn.getResponseCode();
                    if (status < 200 || status >= 300) {
                        String raw = readAll(conn.getErrorStream());
                        RuntimeException error =
                                errorFromBody(status, raw, p.key);
                        if (!RETRY_STATUS.contains(status)
                                || attempt >= retries) throw error;
                        sleepBackoff(p.cfg, attempt,
                                conn.getHeaderField("Retry-After"));
                        continue;
                    }
                    String ctype = conn.getContentType();
                    if (ctype == null
                            || !ctype.contains("text/event-stream")) {
                        Map<String, Object> result = parseCompletion(
                                readAll(conn.getInputStream()), p);
                        String text = String.valueOf(result.get("text"));
                        if (!text.isEmpty()) {
                            if (callback != null)
                                SahlRT.callFn(callback, text);
                            List<Object> chunks = new ArrayList<>();
                            chunks.add(text);
                            result.put("أجزاء", chunks);
                            result.put("chunks", chunks);
                        }
                        return result;
                    }
                    return readSse(conn.getInputStream(), p, callback);
                } catch (RuntimeException e) {
                    throw e;
                } catch (Exception e) {
                    RuntimeException error = new RuntimeException(
                            "مش قادر أوصل لمزود الذكاء «"
                            + p.cfg.get("base_url") + "»: "
                            + redact(e.getMessage(), p.key));
                    if (attempt >= retries) throw error;
                    sleepBackoff(p.cfg, attempt, null);
                } finally {
                    if (conn != null) conn.disconnect();
                }
            }
            throw new RuntimeException("طلب الذكاء المتدفق فشل");
        }, p.cfg);
    }

    private static Map<String, Object> readSse(InputStream in, Prepared p,
                                               Object callback)
            throws Exception {
        List<Object> chunks = new ArrayList<>();
        StringBuilder text = new StringBuilder();
        Object usage = null;
        String finish = "";
        String model = String.valueOf(p.cfg.get("model"));
        String id = "";
        List<Object> toolCalls = new ArrayList<>();
        List<String> dataLines = new ArrayList<>();
        BufferedReader reader = new BufferedReader(
                new InputStreamReader(in, StandardCharsets.UTF_8));
        try {
            String line;
            boolean done = false;
            while (!done && (line = reader.readLine()) != null) {
                if (line.isEmpty()) {
                    if (!dataLines.isEmpty()) {
                        String data = String.join("\n", dataLines);
                        dataLines.clear();
                        if (data.trim().equals("[DONE]")) { done = true; break; }
                        Object[] state = dispatchSse(data, p, callback,
                                chunks, text, toolCalls);
                        if (state[0] != null) usage = state[0];
                        if (!String.valueOf(state[1]).isEmpty())
                            finish = String.valueOf(state[1]);
                        model = String.valueOf(state[2]);
                        id = String.valueOf(state[3]);
                    }
                } else if (line.startsWith(":")) {
                    // تعليق/نبضة SSE
                } else if (line.startsWith("data:")) {
                    String data = line.substring(5);
                    dataLines.add(data.startsWith(" ")
                            ? data.substring(1) : data);
                }
            }
            if (!done && !dataLines.isEmpty()) {
                String data = String.join("\n", dataLines);
                if (!data.trim().equals("[DONE]")) {
                    Object[] state = dispatchSse(data, p, callback,
                            chunks, text, toolCalls);
                    if (state[0] != null) usage = state[0];
                    if (!String.valueOf(state[1]).isEmpty())
                        finish = String.valueOf(state[1]);
                    model = String.valueOf(state[2]);
                    id = String.valueOf(state[3]);
                }
            }
        } catch (RuntimeException e) {
            throw e;
        } catch (Exception e) {
            String partial = text.toString();
            throw new RuntimeException("تدفق الذكاء اتقطع في النص: "
                    + redact(e.getMessage(), p.key)
                    + (partial.isEmpty() ? ""
                       : " — النص الجزئي: " + partial.substring(0,
                               Math.min(200, partial.length()))));
        } finally {
            reader.close();
        }
        return resultDict(text.toString(), model, finish, usage, id,
                chunks, toolCalls.isEmpty() ? null : toolCalls);
    }

    private static Object[] dispatchSse(String data, Prepared p,
                                        Object callback,
                                        List<Object> chunks,
                                        StringBuilder text,
                                        List<Object> toolCalls) {
        Object parsed;
        try { parsed = SahlStd.jsonParse(data); }
        catch (RuntimeException e) {
            String snippet = data.trim();
            if (snippet.length() > 200) snippet = snippet.substring(0, 200);
            throw new RuntimeException("جزء تدفق ذكاء مش JSON سليم: "
                    + redact(snippet, p.key));
        }
        if (!(parsed instanceof Map))
            throw new RuntimeException("جزء تدفق ذكاء مش قاموس JSON");
        Map<?, ?> event = (Map<?, ?>) parsed;
        if (event.get("error") != null)
            throw errorFromBody(200, data, p.key);
        String finish = "";
        Object choices = event.get("choices");
        if (choices instanceof List) {
            for (Object choiceObj : (List<?>) choices) {
                if (!(choiceObj instanceof Map)) continue;
                Map<?, ?> choice = (Map<?, ?>) choiceObj;
                Object deltaObj = choice.get("delta");
                if (deltaObj == null) deltaObj = choice.get("message");
                Map<?, ?> delta = deltaObj instanceof Map
                        ? (Map<?, ?>) deltaObj : new LinkedHashMap<>();
                String piece = contentText(delta.get("content"));
                if (!piece.isEmpty()) {
                    chunks.add(piece);
                    text.append(piece);
                    if (callback != null) SahlRT.callFn(callback, piece);
                }
                if (delta.get("tool_calls") instanceof List)
                    toolCalls.addAll((List<?>) delta.get("tool_calls"));
                if (choice.get("finish_reason") != null)
                    finish = String.valueOf(choice.get("finish_reason"));
            }
        }
        Object model = event.get("model");
        Object id = event.get("id");
        return new Object[]{event.get("usage"), finish,
                model == null ? String.valueOf(p.cfg.get("model")) : model,
                id == null ? "" : id};
    }

    // ================= WebSocket (مقبس_ويب) =================
    private static final String WS_GUID =
            "258EAFA5-E914-47DA-95CA-C5AB0DC85B11";
    private static final int WS_MAX_MESSAGE = 4 * 1024 * 1024;

    public static final class WsHandle {
        final String url;
        volatile String state = "connecting";
        volatile String error = "";
        volatile String protocol = "";
        final LinkedBlockingQueue<String> queue =
                new LinkedBlockingQueue<>();
        Socket socket;
        InputStream in;
        OutputStream out;
        final Object sendLock = new Object();
        Object onMessage, onOpen, onError, onClose;
        volatile boolean closedByUser = false;

        WsHandle(String url) { this.url = url; }

        public String toString() {
            return "<مقبس_ويب " + state + " " + url + ">";
        }
    }

    private static void fire(Object fn, Object... args) {
        if (fn == null) return;
        try { SahlRT.callFn(fn, args); }
        catch (Throwable ignored) { /* دالة رد المستخدم ماتوقعش القارئ */ }
    }

    /** مقبس_ويب(رابط، خيارات/دالة_رسالة؟، دالة_رسالة؟). */
    public static Object websocket(Object... a) {
        need(a, 1, 3, "مقبس_ويب");
        if (!(a[0] instanceof String))
            throw new RuntimeException(
                    "مقبس_ويب بتاخد رابط نصي ws:// أو wss://");
        String url = (String) a[0];
        Map<String, Object> opts = new LinkedHashMap<>();
        Object callback = a.length > 2 ? a[2] : null;
        if (a.length > 1 && a[1] instanceof Map) {
            String[][] aliases = {
                {"ترويسات", "headers"}, {"headers", "headers"},
                {"مهلة", "timeout"}, {"timeout", "timeout"},
                {"بروتوكولات", "protocols"}, {"protocols", "protocols"},
                {"عند_رسالة", "on_message"}, {"on_message", "on_message"},
                {"عند_فتح", "on_open"}, {"on_open", "on_open"},
                {"عند_خطأ", "on_error"}, {"عند_خطا", "on_error"},
                {"on_error", "on_error"},
                {"عند_اغلاق", "on_close"}, {"عند_إغلاق", "on_close"},
                {"on_close", "on_close"},
                {"مفتاح_آمن", "secure_key"}, {"secure_key", "secure_key"},
                {"متغير_بيئة", "env_var"}, {"env_var", "env_var"},
            };
            for (Map.Entry<?, ?> e : ((Map<?, ?>) a[1]).entrySet()) {
                String key = String.valueOf(e.getKey());
                String canon = null;
                for (String[] row : aliases)
                    if (row[0].equals(key)) { canon = row[1]; break; }
                if (canon == null)
                    throw new RuntimeException("خيار مقبس ويب مش معروف «"
                            + key + "» — المتاح: ترويسات، مهلة، بروتوكولات، "
                            + "عند_رسالة، عند_فتح، عند_خطأ، عند_اغلاق، "
                            + "مفتاح_آمن، متغير_بيئة");
                if (!opts.containsKey(canon)) opts.put(canon, e.getValue());
            }
        } else if (a.length > 1 && a[1] != null) {
            if (callback != null)
                throw new RuntimeException(
                        "مقبس_ويب: القيمة التانية يا قاموس خيارات يا دالة رسالة");
            callback = a[1];
        }
        if (callback != null) opts.put("on_message", callback);
        double timeout = 15;
        if (opts.get("timeout") != null) {
            if (!(opts.get("timeout") instanceof Number))
                throw new RuntimeException(
                        "خيار مقبس الويب «مهلة» لازم رقم من 1 لـ 120");
            timeout = ((Number) opts.get("timeout")).doubleValue();
            if (timeout < 1 || timeout > 120)
                throw new RuntimeException(
                        "خيار مقبس الويب «مهلة» لازم رقم من 1 لـ 120");
        }
        Map<String, Object> headers = new LinkedHashMap<>();
        if (opts.get("headers") != null) {
            if (!(opts.get("headers") instanceof Map))
                throw new RuntimeException(
                        "خيار مقبس الويب «ترويسات» لازم يكون قاموس");
            for (Map.Entry<?, ?> e
                    : ((Map<?, ?>) opts.get("headers")).entrySet())
                headers.put(String.valueOf(e.getKey()),
                        String.valueOf(e.getValue()));
        }
        if (opts.get("secure_key") != null
                || opts.get("env_var") != null) {
            Map<String, Object> keyCfg = new LinkedHashMap<>();
            keyCfg.put("secure_key", opts.get("secure_key") == null
                    ? DEFAULT_SECURE_KEY : opts.get("secure_key"));
            keyCfg.put("env_var", opts.get("env_var") == null
                    ? DEFAULT_ENV : opts.get("env_var"));
            String key = resolveKey(keyCfg);
            if (key == null)
                throw new RuntimeException(
                        "مفيش مفتاح لمقبس الويب في التخزين الآمن أو متغير "
                        + "البيئة — احفظه بـ احفظ_آمن الأول");
            if (!headers.containsKey("Authorization"))
                headers.put("Authorization", "Bearer " + key);
        }

        WsHandle handle = new WsHandle(url);
        handle.onMessage = opts.get("on_message");
        handle.onOpen = opts.get("on_open");
        handle.onError = opts.get("on_error");
        handle.onClose = opts.get("on_close");
        connectWs(handle, headers, opts.get("protocols"), timeout);
        handle.state = "open";
        Thread reader = new Thread(() -> readWsLoop(handle),
                "sahl-websocket");
        reader.setDaemon(true);
        reader.start();
        fire(handle.onOpen);
        return handle;
    }

    private static void connectWs(WsHandle handle,
                                  Map<String, Object> headers,
                                  Object protocols, double timeout) {
        URI uri;
        try { uri = new URI(handle.url); }
        catch (Exception e) {
            throw new RuntimeException("رابط مقبس ويب غلط «" + handle.url
                    + "» — لازم يبدأ بـ ws:// أو wss://");
        }
        boolean secure = "wss".equals(uri.getScheme());
        if ((!secure && !"ws".equals(uri.getScheme()))
                || uri.getHost() == null)
            throw new RuntimeException("رابط مقبس ويب غلط «" + handle.url
                    + "» — لازم يبدأ بـ ws:// أو wss://");
        if (uri.getUserInfo() != null || uri.getFragment() != null)
            throw new RuntimeException(
                    "رابط مقبس الويب ماينفعش يكون فيه كلمة سر أو جزء (#) — "
                    + "المفتاح من التخزين الآمن في خيارات المقبس");
        int port = uri.getPort() >= 0 ? uri.getPort()
                : (secure ? 443 : 80);
        int timeoutMs = (int) (timeout * 1000);
        Socket socket;
        try {
            socket = new Socket();
            socket.connect(new java.net.InetSocketAddress(
                    uri.getHost(), port), timeoutMs);
            if (secure) {
                SSLSocket ssl = (SSLSocket) ((SSLSocketFactory)
                        SSLSocketFactory.getDefault())
                        .createSocket(socket, uri.getHost(), port, true);
                SSLParameters params = ssl.getSSLParameters();
                params.setEndpointIdentificationAlgorithm("HTTPS");
                ssl.setSSLParameters(params);
                ssl.setSoTimeout(timeoutMs);
                ssl.startHandshake();
                socket = ssl;
            }
            socket.setSoTimeout(timeoutMs);
            handle.socket = socket;
            handle.in = socket.getInputStream();
            handle.out = socket.getOutputStream();
        } catch (Exception e) {
            throw new RuntimeException("مش قادر أوصل لمقبس الويب «"
                    + handle.url + "»: " + e.getMessage());
        }
        String path = uri.getRawPath() == null
                || uri.getRawPath().isEmpty() ? "/" : uri.getRawPath();
        if (uri.getRawQuery() != null) path += "?" + uri.getRawQuery();
        byte[] nonce = new byte[16];
        RANDOM.nextBytes(nonce);
        String wsKey = Base64.getEncoder().encodeToString(nonce);
        String hostHeader = uri.getHost()
                + (((secure && port != 443) || (!secure && port != 80))
                   ? ":" + port : "");
        StringBuilder request = new StringBuilder()
                .append("GET ").append(path).append(" HTTP/1.1\r\n")
                .append("Host: ").append(hostHeader).append("\r\n")
                .append("Upgrade: websocket\r\n")
                .append("Connection: Upgrade\r\n")
                .append("Sec-WebSocket-Key: ").append(wsKey)
                .append("\r\n")
                .append("Sec-WebSocket-Version: 13\r\n")
                .append("User-Agent: Sahl/1.0\r\n");
        if (protocols instanceof List
                && !((List<?>) protocols).isEmpty()) {
            List<String> names = new ArrayList<>();
            for (Object p : (List<?>) protocols)
                names.add(String.valueOf(p));
            request.append("Sec-WebSocket-Protocol: ")
                    .append(String.join(", ", names)).append("\r\n");
        }
        for (Map.Entry<String, Object> e : headers.entrySet())
            request.append(e.getKey()).append(": ").append(e.getValue())
                    .append("\r\n");
        request.append("\r\n");
        try {
            handle.out.write(request.toString()
                    .getBytes(StandardCharsets.UTF_8));
            handle.out.flush();
            ByteArrayOutputStream head = new ByteArrayOutputStream();
            int matched = 0;
            byte[] terminator = {'\r', '\n', '\r', '\n'};
            while (matched < 4) {
                int b = handle.in.read();
                if (b < 0) throw new EOFException(
                        "الخادم قفل قبل ما يكمل المصافحة");
                head.write(b);
                if (head.size() > 65536) throw new RuntimeException(
                        "رد مصافحة مقبس الويب كبير زيادة");
                matched = b == terminator[matched] ? matched + 1
                        : (b == '\r' ? 1 : 0);
            }
            String headText = new String(head.toByteArray(),
                    StandardCharsets.ISO_8859_1);
            String statusLine = headText.split("\r\n", 2)[0];
            if (!statusLine.contains(" 101"))
                throw new RuntimeException("الخادم رفض مقبس الويب ("
                        + statusLine.trim()
                        + ") — اتأكد إن الرابط WebSocket فعلاً");
            String expected = Base64.getEncoder().encodeToString(
                    MessageDigest.getInstance("SHA-1").digest(
                            (wsKey + WS_GUID)
                                    .getBytes(StandardCharsets.US_ASCII)));
            Map<String, String> responseHeaders = new LinkedHashMap<>();
            for (String row : headText.split("\r\n")) {
                int colon = row.indexOf(':');
                if (colon > 0)
                    responseHeaders.put(row.substring(0, colon).trim()
                            .toLowerCase(Locale.ROOT),
                            row.substring(colon + 1).trim());
            }
            if (!expected.equals(
                    responseHeaders.get("sec-websocket-accept")))
                throw new RuntimeException(
                        "مصافحة مقبس الويب غلط: Sec-WebSocket-Accept "
                        + "مش مطابقة");
            String protocol =
                    responseHeaders.get("sec-websocket-protocol");
            handle.protocol = protocol == null ? "" : protocol;
            socket.setSoTimeout(0);
        } catch (RuntimeException e) {
            closeQuietly(handle);
            throw e;
        } catch (Exception e) {
            closeQuietly(handle);
            throw new RuntimeException("مصافحة مقبس الويب فشلت مع «"
                    + handle.url + "»: " + e.getMessage());
        }
    }

    private static void closeQuietly(WsHandle handle) {
        try { if (handle.socket != null) handle.socket.close(); }
        catch (Exception ignored) { }
    }

    private static void sendFrame(WsHandle handle, int opcode,
                                  byte[] payload, boolean fin)
            throws Exception {
        byte[] mask = new byte[4];
        RANDOM.nextBytes(mask);
        ByteArrayOutputStream frame = new ByteArrayOutputStream();
        frame.write((fin ? 0x80 : 0) | opcode);
        int length = payload.length;
        if (length < 126) {
            frame.write(0x80 | length);
        } else if (length <= 0xFFFF) {
            frame.write(0x80 | 126);
            frame.write((length >> 8) & 0xFF);
            frame.write(length & 0xFF);
        } else {
            frame.write(0x80 | 127);
            for (int i = 7; i >= 0; i--)
                frame.write((int) ((length >> (8 * i)) & 0xFF));
        }
        frame.write(mask);
        for (int i = 0; i < payload.length; i++)
            frame.write(payload[i] ^ mask[i % 4]);
        synchronized (handle.sendLock) {
            handle.out.write(frame.toByteArray());
            handle.out.flush();
        }
    }

    private static byte[] readExact(WsHandle handle, int n)
            throws Exception {
        byte[] out = new byte[n];
        int offset = 0;
        while (offset < n) {
            int read = handle.in.read(out, offset, n - offset);
            if (read < 0) throw new EOFException(
                    "الاتصال اتقفل من الطرف التاني");
            offset += read;
        }
        return out;
    }

    private static void readWsLoop(WsHandle handle) {
        ByteArrayOutputStream fragments = new ByteArrayOutputStream();
        int fragmentOpcode = -1;
        try {
            while (!handle.closedByUser) {
                byte[] first = readExact(handle, 2);
                boolean fin = (first[0] & 0x80) != 0;
                int opcode = first[0] & 0x0F;
                boolean masked = (first[1] & 0x80) != 0;
                long length = first[1] & 0x7F;
                if (length == 126) {
                    byte[] ext = readExact(handle, 2);
                    length = ((ext[0] & 0xFF) << 8) | (ext[1] & 0xFF);
                } else if (length == 127) {
                    byte[] ext = readExact(handle, 8);
                    length = 0;
                    for (byte b : ext) length = (length << 8) | (b & 0xFF);
                }
                if (length > WS_MAX_MESSAGE)
                    throw new RuntimeException(
                            "رسالة مقبس ويب أكبر من حد 4MB — الاتصال اتقفل");
                byte[] mask = masked ? readExact(handle, 4) : null;
                byte[] payload = readExact(handle, (int) length);
                if (mask != null)
                    for (int i = 0; i < payload.length; i++)
                        payload[i] ^= mask[i % 4];
                if (opcode == 0x9) {
                    sendFrame(handle, 0xA, payload, true);
                    continue;
                }
                if (opcode == 0xA) continue;
                if (opcode == 0x8) break;
                if (opcode == 0x1 || opcode == 0x2) {
                    fragments.reset();
                    fragments.write(payload);
                    fragmentOpcode = opcode;
                } else if (opcode == 0x0) {
                    fragments.write(payload);
                } else {
                    throw new RuntimeException(
                            "إطار مقبس ويب مش معروف (opcode "
                            + opcode + ")");
                }
                if (fragments.size() > WS_MAX_MESSAGE)
                    throw new RuntimeException(
                            "رسالة مقبس ويب أكبر من حد 4MB — الاتصال اتقفل");
                if (fin && fragmentOpcode >= 0) {
                    String text = new String(fragments.toByteArray(),
                            StandardCharsets.UTF_8);
                    fragments.reset();
                    fragmentOpcode = -1;
                    handle.queue.offer(text);
                    fire(handle.onMessage, text);
                }
            }
        } catch (Exception e) {
            if (!handle.closedByUser) {
                handle.state = "error";
                handle.error = String.valueOf(e.getMessage());
                fire(handle.onError, handle.error);
            }
        } finally {
            if (handle.state.equals("open")) handle.state = "closed";
            closeQuietly(handle);
            fire(handle.onClose);
        }
    }

    private static WsHandle needWs(Object value, String name) {
        if (!(value instanceof WsHandle))
            throw new RuntimeException("الدالة «" + name
                    + "» مستنية مقبس من مقبس_ويب(...) أول قيمة");
        return (WsHandle) value;
    }

    /** ابعت_مقبس(مقبس، نص). */
    public static Object websocketSend(Object... a) {
        need(a, 2, 2, "ابعت_مقبس");
        WsHandle handle = needWs(a[0], "ابعت_مقبس");
        if (!handle.state.equals("open"))
            throw new RuntimeException("مقبس الويب مش مفتوح (حالته "
                    + handle.state + ") — ماينفعش تبعت عليه");
        try {
            byte[] data = SahlRT.text(a[1])
                    .getBytes(StandardCharsets.UTF_8);
            boolean first = true;
            int offset = 0;
            while (true) {
                int chunk = Math.min(65536, data.length - offset);
                byte[] part = Arrays.copyOfRange(data, offset,
                        offset + chunk);
                offset += chunk;
                boolean last = offset >= data.length;
                sendFrame(handle, first ? 0x1 : 0x0, part, last);
                first = false;
                if (last) break;
            }
        } catch (Exception e) {
            handle.state = "error";
            handle.error = "إرسال مقبس الويب فشل: " + e.getMessage();
            fire(handle.onError, handle.error);
            throw new RuntimeException(handle.error);
        }
        return true;
    }

    /** استقبل_مقبس(مقبس، مهلة_ثواني?): رسالة أو فاضي عند انتهاء المهلة. */
    public static Object websocketReceive(Object... a) {
        need(a, 1, 2, "استقبل_مقبس");
        WsHandle handle = needWs(a[0], "استقبل_مقبس");
        double timeout = 5;
        if (a.length > 1) {
            if (!(a[1] instanceof Number))
                throw new RuntimeException(
                        "مهلة استقبل_مقبس لازم رقم من 0 لـ 300 ثانية");
            timeout = ((Number) a[1]).doubleValue();
            if (timeout < 0 || timeout > 300)
                throw new RuntimeException(
                        "مهلة استقبل_مقبس لازم رقم من 0 لـ 300 ثانية");
        }
        try {
            return handle.queue.poll((long) (timeout * 1000),
                    TimeUnit.MILLISECONDS);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            return null;
        }
    }

    /** اقفل_مقبس(مقبس). */
    public static Object websocketClose(Object... a) {
        need(a, 1, 1, "اقفل_مقبس");
        WsHandle handle = needWs(a[0], "اقفل_مقبس");
        handle.closedByUser = true;
        if (handle.state.equals("open")) {
            handle.state = "closed";
            try { sendFrame(handle, 0x8, new byte[0], true); }
            catch (Exception ignored) { }
        }
        closeQuietly(handle);
        return true;
    }

    /** حالة_مقبس(مقبس): قاموس حالة/رابط/خطأ/بروتوكول. */
    public static Object websocketStatus(Object... a) {
        need(a, 1, 1, "حالة_مقبس");
        WsHandle handle = needWs(a[0], "حالة_مقبس");
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("الحالة", handle.state); out.put("state", handle.state);
        out.put("الرابط", handle.url); out.put("url", handle.url);
        out.put("خطأ", handle.error); out.put("error", handle.error);
        out.put("بروتوكول", handle.protocol);
        out.put("protocol", handle.protocol);
        out.put("رسائل_منتظرة", (long) handle.queue.size());
        out.put("queued", (long) handle.queue.size());
        return out;
    }
}
