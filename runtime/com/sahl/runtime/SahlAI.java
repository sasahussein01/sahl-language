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
        {"نموذج_تضمين", "embedding_model"},
        {"embedding_model", "embedding_model"},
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
                        || k.equals("stream") || k.equals("tools"))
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
        Object embeddingModel = cfg.get("embedding_model");
        if (embeddingModel != null) {
            if (!(embeddingModel instanceof String))
                throw new RuntimeException(
                        "إعداد الذكاء «نموذج_تضمين» لازم يكون نص");
            String em = ((String) embeddingModel).trim();
            if (!em.isEmpty()) {
                out.put("نموذج_تضمين", em);
                out.put("embedding_model", em);
            }
        }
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
            Object toolCalls = pick(map, "tool_calls", "نداءات_أدوات");
            if (content == null && toolCalls != null) content = "";
            if (!(content instanceof String))
                throw new RuntimeException("محتوى رسالة الذكاء رقم "
                        + (i + 1) + " لازم يكون نص");
            item.put("role", role);
            item.put("content", content);
            Object name = pick(map, "name", "اسم");
            if (name != null) item.put("name", String.valueOf(name));
            if (toolCalls != null) {
                if (!(toolCalls instanceof List))
                    throw new RuntimeException(
                            "«نداءات_أدوات» في رسالة المساعد لازم "
                            + "تكون قائمة");
                item.put("tool_calls", toolCalls);
            }
            Object toolCallId = pick(map, "tool_call_id",
                    "معرف_نداء_أداة");
            if (toolCallId != null)
                item.put("tool_call_id", String.valueOf(toolCallId));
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
        return payload(p, stream, p.messages, null);
    }

    private static Map<String, Object> payload(Prepared p, boolean stream,
            List<Object> messages, List<Object> wireTools) {
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("model", p.cfg.get("model"));
        body.put("messages", messages);
        body.put("stream", stream);
        if (wireTools != null && !wireTools.isEmpty()) {
            body.put("tools", wireTools);
            body.put("tool_choice", "auto");
        }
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
        return connect(p, stream, p.messages, null);
    }

    private static HttpURLConnection connect(Prepared p, boolean stream,
            List<Object> messages, List<Object> wireTools)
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
        byte[] data = ((String) SahlStd.jsonStringify(
                payload(p, stream, messages, wireTools)))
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
                    mergeToolCallDeltas(toolCalls,
                            (List<?>) delta.get("tool_calls"));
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

    // ================= موجة 23: أدوات/تضمين/نماذج/رموز =================
    private static String schemaType(String kind) {
        switch (kind.trim().toLowerCase(Locale.ROOT)) {
            case "نص": case "string": return "string";
            case "رقم": case "number": return "number";
            case "صحيح": case "integer": return "integer";
            case "منطقي": case "boolean": return "boolean";
            case "قائمة": case "array": return "array";
            case "قاموس": case "object": return "object";
            default: throw new RuntimeException(
                    "نوع معامل أداة مش معروف «" + kind + "» — المتاح: "
                    + "نص، رقم، صحيح، منطقي، قائمة، قاموس");
        }
    }

    private static Map<String, Object> propSchema(Object spec) {
        Map<String, Object> out = new LinkedHashMap<>();
        if (spec instanceof String) {
            out.put("type", schemaType((String) spec));
            return out;
        }
        if (spec instanceof Map) {
            Map<?, ?> map = (Map<?, ?>) spec;
            Object kind = pick(map, "type", "نوع");
            out.put("type", schemaType(kind == null ? "string"
                    : String.valueOf(kind)));
            Object desc = pick(map, "description", "وصف");
            if (desc != null) out.put("description", String.valueOf(desc));
            Object enumVals = pick(map, "enum", "قيم");
            if (enumVals instanceof List) out.put("enum", enumVals);
            Object items = pick(map, "items", "عناصر");
            if (items != null) out.put("items", propSchema(items));
            return out;
        }
        throw new RuntimeException(
                "مواصفة معامل الأداة لازم تكون نص نوع أو قاموس");
    }

    private static Map<String, Object> schemaFromParams(Object params) {
        Map<String, Object> schema = new LinkedHashMap<>();
        schema.put("type", "object");
        Map<String, Object> properties = new LinkedHashMap<>();
        List<Object> required = new ArrayList<>();
        if (params == null) {
            schema.put("properties", properties);
            return schema;
        }
        if (!(params instanceof Map))
            throw new RuntimeException(
                    "معاملات «أداة_ذكاء» لازم تكون قاموس: "
                    + "{\"المدينة\": \"نص\"} أو مخطط خصائص/مطلوب");
        Map<?, ?> map = (Map<?, ?>) params;
        Object props = pick(map, "properties", "خصائص");
        if (props != null || map.containsKey("type")
                || map.containsKey("نوع")) {
            if (!(props instanceof Map))
                throw new RuntimeException(
                        "«خصائص» معاملات الأداة لازم تكون قاموس");
            for (Map.Entry<?, ?> e : ((Map<?, ?>) props).entrySet())
                properties.put(String.valueOf(e.getKey()),
                        propSchema(e.getValue()));
            Object req = pick(map, "required", "مطلوب");
            if (req instanceof List)
                for (Object r : (List<?>) req)
                    required.add(String.valueOf(r));
        } else {
            for (Map.Entry<?, ?> e : map.entrySet()) {
                properties.put(String.valueOf(e.getKey()),
                        propSchema(e.getValue()));
                if (e.getValue() instanceof Map) {
                    Map<?, ?> spec = (Map<?, ?>) e.getValue();
                    if (SahlRT.truthy(pick(spec, "مطلوب", "required")))
                        required.add(String.valueOf(e.getKey()));
                }
            }
        }
        schema.put("properties", properties);
        if (!required.isEmpty()) schema.put("required", required);
        return schema;
    }

    /** أداة_ذكاء(اسم_لاتيني، وصف، معاملات؟، دالة؟). */
    public static Object aiTool(Object... a) {
        need(a, 2, 4, "أداة_ذكاء");
        String name = a[0] instanceof String ? (String) a[0] : "";
        if (!name.matches("[A-Za-z0-9_-]{1,64}"))
            throw new RuntimeException(
                    "اسم أداة الذكاء «" + a[0] + "» غلط — المزود "
                    + "بيطلب حروف لاتينية وأرقام و_ و- بس (لحد 64)، "
                    + "زي get_weather. الوصف والمعاملات بالعربي عادي");
        String desc = a[1] instanceof String ? (String) a[1] : "";
        if (desc.trim().isEmpty())
            throw new RuntimeException(
                    "«أداة_ذكاء» محتاجة وصف واضح للنموذج يفهم بيه "
                    + "امتى يستخدم الأداة");
        Map<String, Object> schema = schemaFromParams(
                a.length > 2 ? a[2] : null);
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("__ai_tool", true);
        out.put("اسم", name); out.put("name", name);
        out.put("وصف", desc); out.put("description", desc);
        out.put("معاملات", schema); out.put("parameters", schema);
        out.put("دالة", a.length > 3 ? a[3] : null);
        return out;
    }

    @SuppressWarnings("unchecked")
    private static void mergeToolCallDeltas(List<Object> acc,
                                            List<?> deltas) {
        for (Object deltaObj : deltas) {
            if (!(deltaObj instanceof Map)) continue;
            Map<?, ?> delta = (Map<?, ?>) deltaObj;
            Object idxObj = delta.get("index");
            int idx = idxObj instanceof Number
                    ? ((Number) idxObj).intValue() : acc.size();
            while (acc.size() <= idx) {
                Map<String, Object> slot = new LinkedHashMap<>();
                slot.put("id", ""); slot.put("type", "function");
                Map<String, Object> fn = new LinkedHashMap<>();
                fn.put("name", ""); fn.put("arguments", "");
                slot.put("function", fn);
                acc.add(slot);
            }
            Map<String, Object> slot =
                    (Map<String, Object>) acc.get(idx);
            if (delta.get("id") != null)
                slot.put("id", String.valueOf(delta.get("id")));
            if (delta.get("type") != null)
                slot.put("type", String.valueOf(delta.get("type")));
            if (delta.get("function") instanceof Map) {
                Map<?, ?> fn = (Map<?, ?>) delta.get("function");
                Map<String, Object> slotFn = (Map<String, Object>)
                        slot.get("function");
                if (fn.get("name") != null)
                    slotFn.put("name", String.valueOf(
                            slotFn.get("name")) + fn.get("name"));
                if (fn.get("arguments") != null)
                    slotFn.put("arguments", String.valueOf(
                            slotFn.get("arguments"))
                            + fn.get("arguments"));
            }
        }
    }

    private static Map<String, Object> chatOnce(Prepared p,
            List<Object> messages, List<Object> wireTools) {
        int retries = ((Number) p.cfg.get("retries")).intValue();
        RuntimeException last = null;
        for (int attempt = 0; attempt <= retries; attempt++) {
            HttpURLConnection conn = null;
            try {
                conn = connect(p, false, messages, wireTools);
                int status = conn.getResponseCode();
                String raw = readAll(status >= 400
                        ? conn.getErrorStream() : conn.getInputStream());
                if (status >= 200 && status < 300)
                    return parseCompletion(raw, p);
                last = errorFromBody(status, raw, p.key);
                if (!RETRY_STATUS.contains(status) || attempt >= retries)
                    throw last;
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
    }

    private static String toolResultText(Object value) {
        String text;
        if (value == null) text = "";
        else if (value instanceof String) text = (String) value;
        else if (value instanceof Boolean)
            text = (Boolean) value ? "true" : "false";
        else {
            try { text = (String) SahlStd.jsonStringify(value); }
            catch (RuntimeException e) { text = String.valueOf(value); }
        }
        return text.length() > 8000 ? text.substring(0, 8000) : text;
    }

    /** محادثة_ذكاء_بأدوات(اعداد، رسائل، أدوات، جولات؟) — حلقة نداء
     *  أدوات: دوال الأدوات بتتنادى على خيط عامل، مش خيط الواجهة. */
    public static Object aiChatTools(Object... a) {
        need(a, 3, 4, "محادثة_ذكاء_بأدوات");
        final Prepared p = prepare(a[0], a[1]);
        if (!(a[2] instanceof List) || ((List<?>) a[2]).isEmpty())
            throw new RuntimeException(
                    "«محادثة_ذكاء_بأدوات» محتاجة قائمة أدوات من "
                    + "«أداة_ذكاء(...)»");
        List<?> tools = (List<?>) a[2];
        if (tools.size() > 64)
            throw new RuntimeException(
                    "أدوات الذكاء حدها 64 أداة في المحادثة");
        final int maxRounds;
        if (a.length > 3) {
            if (!(a[3] instanceof Number)
                    || ((Number) a[3]).doubleValue()
                       != Math.floor(((Number) a[3]).doubleValue())
                    || ((Number) a[3]).intValue() < 1
                    || ((Number) a[3]).intValue() > 20)
                throw new RuntimeException(
                        "جولات «محادثة_ذكاء_بأدوات» من 1 لـ20");
            maxRounds = ((Number) a[3]).intValue();
        } else maxRounds = 5;
        final List<Object> wire = new ArrayList<>();
        final Map<String, Map<?, ?>> byName = new LinkedHashMap<>();
        for (Object toolObj : tools) {
            if (!(toolObj instanceof Map)
                    || !Boolean.TRUE.equals(
                            ((Map<?, ?>) toolObj).get("__ai_tool")))
                throw new RuntimeException(
                        "كل أداة لازم تتعرف بـ«أداة_ذكاء(اسم، وصف، "
                        + "معاملات، دالة)»");
            Map<?, ?> tool = (Map<?, ?>) toolObj;
            String name = String.valueOf(tool.get("name"));
            if (byName.containsKey(name))
                throw new RuntimeException(
                        "أداة ذكاء مكررة الاسم «" + name + "»");
            if (tool.get("دالة") == null)
                throw new RuntimeException(
                        "الأداة «" + name + "» مفيهاش دالة تنفيذ — "
                        + "مرر الدالة رابع قيمة في «أداة_ذكاء»");
            byName.put(name, tool);
            Map<String, Object> fn = new LinkedHashMap<>();
            fn.put("name", name);
            fn.put("description", tool.get("description"));
            fn.put("parameters", tool.get("parameters"));
            Map<String, Object> spec = new LinkedHashMap<>();
            spec.put("type", "function"); spec.put("function", fn);
            wire.add(spec);
        }
        return runBlocking(() -> {
            List<Object> history = new ArrayList<>(p.messages);
            List<Object> log = new ArrayList<>();
            Map<String, Object> result = null;
            for (int round = 1; round <= maxRounds; round++) {
                result = chatOnce(p, history, wire);
                Object callsObj = result.get("tool_calls");
                List<?> calls = callsObj instanceof List
                        ? (List<?>) callsObj : new ArrayList<>();
                if (calls.isEmpty()) {
                    result.put("سجل_أدوات", log);
                    result.put("tool_log", log);
                    result.put("جولات", (long) round);
                    result.put("rounds", (long) round);
                    List<Object> full = new ArrayList<>(history);
                    Map<String, Object> last = new LinkedHashMap<>();
                    last.put("role", "assistant");
                    last.put("content", result.get("text"));
                    full.add(last);
                    result.put("رسائل", full);
                    return result;
                }
                Map<String, Object> assistant = new LinkedHashMap<>();
                assistant.put("role", "assistant");
                assistant.put("content", result.get("text"));
                assistant.put("tool_calls", calls);
                history.add(assistant);
                for (Object callObj : calls) {
                    Map<?, ?> call = callObj instanceof Map
                            ? (Map<?, ?>) callObj : new LinkedHashMap<>();
                    Map<?, ?> fnSpec = call.get("function") instanceof Map
                            ? (Map<?, ?>) call.get("function")
                            : new LinkedHashMap<>();
                    String name = fnSpec.get("name") == null ? ""
                            : String.valueOf(fnSpec.get("name"));
                    Object rawArgs = fnSpec.get("arguments") == null
                            ? "{}" : fnSpec.get("arguments");
                    Map<String, Object> entry = new LinkedHashMap<>();
                    entry.put("أداة", name); entry.put("tool", name);
                    entry.put("جولة", (long) round);
                    entry.put("ناجحة", false); entry.put("ok", false);
                    String text = "";
                    Object args = null;
                    try {
                        args = rawArgs instanceof String
                                ? SahlStd.jsonParse(rawArgs) : rawArgs;
                        if (!(args instanceof Map))
                            throw new RuntimeException(
                                    "معاملات الأداة لازم تكون قاموس");
                    } catch (RuntimeException e) {
                        text = "خطأ: معاملات أداة مش JSON سليم: "
                                + e.getMessage();
                        entry.put("خطأ", text);
                        args = null;
                    }
                    if (args != null) {
                        entry.put("مدخلات", args);
                        entry.put("arguments", args);
                        Map<?, ?> tool = byName.get(name);
                        if (tool == null) {
                            text = "خطأ: أداة مش معروفة «" + name
                                    + "» — المتاح: " + byName.keySet();
                            entry.put("خطأ", text);
                        } else {
                            List<?> required = new ArrayList<>();
                            if (tool.get("parameters") instanceof Map
                                    && ((Map<?, ?>) tool.get(
                                            "parameters")).get(
                                            "required") instanceof List)
                                required = (List<?>) ((Map<?, ?>) tool
                                        .get("parameters"))
                                        .get("required");
                            List<Object> missing = new ArrayList<>();
                            for (Object r : required)
                                if (!((Map<?, ?>) args).containsKey(
                                        String.valueOf(r)))
                                    missing.add(r);
                            if (!missing.isEmpty()) {
                                text = "خطأ: معاملات ناقصة للأداة «"
                                        + name + "»: " + missing;
                                entry.put("خطأ", text);
                            } else {
                                try {
                                    Object value = SahlRT.callFn(
                                            tool.get("دالة"), args);
                                    text = toolResultText(value);
                                    entry.put("ناجحة", true);
                                    entry.put("ok", true);
                                    entry.put("ناتج", text);
                                    entry.put("result", text);
                                } catch (RuntimeException e) {
                                    text = "خطأ أداة: " + e.getMessage();
                                    entry.put("خطأ", text);
                                }
                            }
                        }
                    }
                    log.add(entry);
                    Map<String, Object> toolMsg = new LinkedHashMap<>();
                    toolMsg.put("role", "tool");
                    toolMsg.put("content", text);
                    toolMsg.put("tool_call_id", call.get("id") == null
                            ? name : String.valueOf(call.get("id")));
                    history.add(toolMsg);
                }
            }
            result.put("سجل_أدوات", log);
            result.put("tool_log", log);
            result.put("جولات", (long) maxRounds);
            result.put("rounds", (long) maxRounds);
            result.put("رسائل", history);
            result.put("سبب_الانتهاء", "حد_الجولات");
            result.put("finish_reason", "tool_round_limit");
            return result;
        }, p.cfg);
    }

    private static Prepared prepareNoModel(Object rawConfig) {
        Prepared p = new Prepared();
        p.cfg = normalize(rawConfig);
        p.key = resolveKey(p.cfg);
        if (p.key == null
                && !Boolean.TRUE.equals(p.cfg.get("allow_no_key")))
            throw new RuntimeException(
                    "مفيش مفتاح API: احفظه بـ احفظ_آمن(\""
                    + p.cfg.get("secure_key") + "\"، المفتاح) أو حطه "
                    + "في متغير بيئة " + p.cfg.get("env_var")
                    + " — المفتاح مايتكتبش في الكود أبداً. لخادم "
                    + "محلي من غير مفتاح حط \"بدون_مفتاح\": صح");
        return p;
    }

    private static String apiUrl(Map<String, Object> cfg,
                                 String suffix) {
        String base = String.valueOf(cfg.get("base_url"));
        if (base.endsWith("/chat/completions"))
            base = base.substring(0,
                    base.length() - "/chat/completions".length());
        return base + suffix;
    }

    private static Object apiJson(Prepared p, String url, Object body,
                                  String method, String what) {
        int retries = ((Number) p.cfg.get("retries")).intValue();
        RuntimeException last = null;
        for (int attempt = 0; attempt <= retries; attempt++) {
            HttpURLConnection conn = null;
            try {
                conn = (HttpURLConnection) new URL(url).openConnection();
                int timeoutMs = (int) (((Number) p.cfg.get("timeout"))
                        .doubleValue() * 1000);
                conn.setRequestMethod(method);
                conn.setConnectTimeout(timeoutMs);
                conn.setReadTimeout(timeoutMs);
                conn.setRequestProperty("Content-Type",
                        "application/json");
                conn.setRequestProperty("Accept", "application/json");
                conn.setRequestProperty("User-Agent", "Sahl/1.0");
                for (Map.Entry<?, ?> e
                        : ((Map<?, ?>) p.cfg.get("headers")).entrySet())
                    conn.setRequestProperty(String.valueOf(e.getKey()),
                            String.valueOf(e.getValue()));
                if (p.key != null)
                    conn.setRequestProperty("Authorization",
                            "Bearer " + p.key);
                SahlSecure.applyPinning(conn);
                if (body != null) {
                    byte[] data = ((String) SahlStd.jsonStringify(body))
                            .getBytes(StandardCharsets.UTF_8);
                    conn.setDoOutput(true);
                    try (OutputStream os = conn.getOutputStream()) {
                        os.write(data);
                    }
                }
                int status = conn.getResponseCode();
                String raw = readAll(status >= 400
                        ? conn.getErrorStream() : conn.getInputStream());
                if (status >= 200 && status < 300) {
                    try { return SahlStd.jsonParse(raw); }
                    catch (RuntimeException e) {
                        String snippet = raw.trim();
                        if (snippet.length() > 200)
                            snippet = snippet.substring(0, 200);
                        throw new RuntimeException(
                                "رد " + what + " مش JSON سليم: "
                                + redact(snippet, p.key));
                    }
                }
                last = errorFromBody(status, raw, p.key);
                if (!RETRY_STATUS.contains(status) || attempt >= retries)
                    throw last;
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
    }

    /** تضمين_ذكاء(اعداد، نص/قائمة) — /embeddings من المزود. */
    public static Object aiEmbed(Object... a) {
        need(a, 2, 2, "تضمين_ذكاء");
        final Prepared p = prepareNoModel(a[0]);
        Object embModel = p.cfg.get("embedding_model");
        final String model = embModel != null
                && !String.valueOf(embModel).isEmpty()
                ? String.valueOf(embModel)
                : String.valueOf(p.cfg.get("model"));
        if (model.isEmpty())
            throw new RuntimeException(
                    "«تضمين_ذكاء» محتاج «نموذج_تضمين» في الإعدادات "
                    + "(أو «نموذج») — اسم نموذج التضمين عند مزودك");
        final List<Object> texts = new ArrayList<>();
        if (a[1] instanceof String) texts.add(a[1]);
        else if (a[1] instanceof List)
            texts.addAll((List<?>) a[1]);
        if (texts.isEmpty() || texts.size() > 128)
            throw new RuntimeException(
                    "«تضمين_ذكاء» بتاخد نص أو قائمة نصوص (لحد 128، "
                    + "مفيهاش فاضي)");
        for (Object t : texts)
            if (!(t instanceof String)
                    || ((String) t).trim().isEmpty())
                throw new RuntimeException(
                        "«تضمين_ذكاء» بتاخد نص أو قائمة نصوص (لحد "
                        + "128، مفيهاش فاضي)");
        return runBlocking(() -> {
            Map<String, Object> body = new LinkedHashMap<>();
            body.put("model", model);
            body.put("input", texts);
            Object parsed = apiJson(p, apiUrl(p.cfg, "/embeddings"),
                    body, "POST", "التضمين");
            Object rows = parsed instanceof Map
                    ? ((Map<?, ?>) parsed).get("data") : null;
            if (!(rows instanceof List)
                    || ((List<?>) rows).size() != texts.size())
                throw new RuntimeException(
                        "رد التضمين مفيهوش متجه لكل نص — اتأكد إن "
                        + "المزود بيدعم /embeddings بنفس شكل OpenAI");
            List<Map<?, ?>> sorted = new ArrayList<>();
            for (Object row : (List<?>) rows)
                sorted.add(row instanceof Map ? (Map<?, ?>) row
                        : new LinkedHashMap<>());
            sorted.sort((x, y) -> Long.compare(
                    longOf(x.get("index")), longOf(y.get("index"))));
            List<Object> vectors = new ArrayList<>();
            for (Map<?, ?> row : sorted) {
                Object vec = row.get("embedding");
                if (!(vec instanceof List) || ((List<?>) vec).isEmpty())
                    throw new RuntimeException(
                            "متجه تضمين غلط الشكل من المزود");
                List<Object> out = new ArrayList<>();
                for (Object x : (List<?>) vec) {
                    if (!(x instanceof Number))
                        throw new RuntimeException(
                                "متجه تضمين غلط الشكل من المزود");
                    out.add(((Number) x).doubleValue());
                }
                vectors.add(out);
            }
            Map<String, Object> result = new LinkedHashMap<>();
            result.put("متجهات", vectors);
            result.put("vectors", vectors);
            long dims = ((List<?>) vectors.get(0)).size();
            result.put("أبعاد", dims);
            result.put("dimensions", dims);
            Object respModel = ((Map<?, ?>) parsed).get("model");
            result.put("نموذج", respModel == null ? model
                    : String.valueOf(respModel));
            result.put("model", result.get("نموذج"));
            Map<String, Object> usage = usageDict(
                    ((Map<?, ?>) parsed).get("usage"));
            result.put("استخدام", usage);
            result.put("usage", usage);
            return result;
        }, p.cfg);
    }

    /** نماذج_ذكاء(اعداد؟) — GET /models من المزود. */
    public static Object aiModels(Object... a) {
        need(a, 0, 1, "نماذج_ذكاء");
        final Prepared p = prepareNoModel(a.length > 0 ? a[0] : null);
        return runBlocking(() -> {
            Object parsed = apiJson(p, apiUrl(p.cfg, "/models"), null,
                    "GET", "النماذج");
            Object rows = parsed instanceof Map
                    ? ((Map<?, ?>) parsed).get("data") : null;
            if (!(rows instanceof List))
                throw new RuntimeException(
                        "رد النماذج مفيهوش قائمة data — اتأكد إن "
                        + "المزود بيدعم /models بنفس شكل OpenAI");
            List<Object> out = new ArrayList<>();
            for (Object rowObj : (List<?>) rows) {
                if (!(rowObj instanceof Map)) continue;
                Map<?, ?> row = (Map<?, ?>) rowObj;
                if (row.get("id") == null) continue;
                Map<String, Object> item = new LinkedHashMap<>();
                item.put("معرف", String.valueOf(row.get("id")));
                item.put("id", String.valueOf(row.get("id")));
                String owner = row.get("owned_by") == null ? ""
                        : String.valueOf(row.get("owned_by"));
                item.put("مملوك_من", owner);
                item.put("owned_by", owner);
                out.add(item);
            }
            return out;
        }, p.cfg);
    }

    private static long estimateText(String value) {
        long arabic = 0;
        for (int i = 0; i < value.length(); i++) {
            char ch = value.charAt(i);
            if (ch >= '\u0600' && ch <= '\u06ff') arabic++;
        }
        double est = arabic / 2.0 + (value.length() - arabic) / 4.0;
        return (long) Math.ceil(est);
    }

    /** تقدير_رموز(نص/رسائل) — تقدير تقريبي مش عدّاد مزود. */
    public static Object estimateTokens(Object... a) {
        need(a, 1, 1, "تقدير_رموز");
        if (a[0] instanceof List) {
            long total = 0;
            for (Object msg : (List<?>) a[0]) {
                Object content = msg instanceof Map
                        ? pick((Map<?, ?>) msg, "content", "محتوى", "نص")
                        : msg;
                total += 4 + estimateText(content == null ? ""
                        : String.valueOf(content));
            }
            return total;
        }
        if (!(a[0] instanceof String))
            throw new RuntimeException(
                    "«تقدير_رموز» بتاخد نص أو قائمة رسائل");
        return estimateText((String) a[0]);
    }

    /** قص_محادثة(رسائل، حد_رموز) — نظام + أحدث ما يكفي الحد. */
    public static Object trimMessages(Object... a) {
        need(a, 2, 2, "قص_محادثة");
        if (!(a[1] instanceof Number)
                || ((Number) a[1]).doubleValue() < 1)
            throw new RuntimeException(
                    "حد «قص_محادثة» لازم رقم رموز موجب");
        long budget = ((Number) a[1]).longValue();
        List<Object> msgs = normalizeMessages(a[0]);
        List<Object> system = new ArrayList<>();
        List<Object> rest = new ArrayList<>();
        for (Object m : msgs) {
            Map<?, ?> msg = (Map<?, ?>) m;
            if ("system".equals(msg.get("role"))) system.add(m);
            else rest.add(m);
        }
        long sysCost = (Long) estimateTokens(system);
        List<Object> kept = new ArrayList<>();
        long used = 0;
        for (int i = rest.size() - 1; i >= 0; i--) {
            List<Object> one = new ArrayList<>();
            one.add(rest.get(i));
            long cost = (Long) estimateTokens(one);
            if (!kept.isEmpty() && used + cost > budget - sysCost)
                break;
            kept.add(0, rest.get(i));
            used += cost;
        }
        while (!kept.isEmpty() && "tool".equals(
                ((Map<?, ?>) kept.get(0)).get("role")))
            kept.remove(0);
        List<Object> out = new ArrayList<>();
        List<Object> all = new ArrayList<>(system);
        all.addAll(kept);
        for (Object m : all) {
            Map<?, ?> msg = (Map<?, ?>) m;
            Map<String, Object> item = new LinkedHashMap<>();
            item.put("دور", msg.get("role"));
            item.put("محتوى", msg.get("content"));
            if (msg.get("tool_calls") != null)
                item.put("نداءات_أدوات", msg.get("tool_calls"));
            if (msg.get("tool_call_id") != null)
                item.put("معرف_نداء_أداة", msg.get("tool_call_id"));
            out.add(item);
        }
        return out;
    }

    /** تشابه_متجهات(أ، ب) — جيب تمام -1..1. */
    public static Object cosineSimilarity(Object... a) {
        need(a, 2, 2, "تشابه_متجهات");
        List<?> va = a[0] instanceof List ? (List<?>) a[0] : null;
        List<?> vb = a[1] instanceof List ? (List<?>) a[1] : null;
        if (va == null || va.isEmpty() || vb == null || vb.isEmpty())
            throw new RuntimeException(
                    "«تشابه_متجهات» بتاخد قائمتين أرقام مش فاضيين");
        if (va.size() != vb.size())
            throw new RuntimeException(
                    "أبعاد المتجهين مختلفة: " + va.size()
                    + " و" + vb.size());
        double dot = 0, na = 0, nb = 0;
        for (int i = 0; i < va.size(); i++) {
            if (!(va.get(i) instanceof Number)
                    || !(vb.get(i) instanceof Number))
                throw new RuntimeException(
                        "«تشابه_متجهات» بتاخد قائمتين أرقام");
            double x = ((Number) va.get(i)).doubleValue();
            double y = ((Number) vb.get(i)).doubleValue();
            dot += x * y; na += x * x; nb += y * y;
        }
        if (na == 0 || nb == 0)
            throw new RuntimeException(
                    "متجه صفري مفيهوش اتجاه للتشابه");
        return Math.max(-1.0, Math.min(1.0,
                dot / (Math.sqrt(na) * Math.sqrt(nb))));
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
