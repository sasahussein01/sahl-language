package com.sahl.integrations;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * SahlJson — مساعدات قراءة/كتابة JSON فوق org.json المدمج في أندرويد.
 * مفيش أي مكتبة خارجية.
 *
 * الحالة: شغال دلوقتي (مترجم ضد android.jar).
 * الصلاحية: مفيش.  مفتاح API: مفيش.
 * التحويل ل Map/List هو الجسر بين JSON وقواميس/قوائم سهل.
 */
public final class SahlJson {

    private SahlJson() {}

    /** بيحلل نص JSON لقاموس. بيرمي JSONException لو النص بايظ. */
    public static JSONObject parseObject(String text) throws JSONException {
        return new JSONObject(text == null ? "{}" : text);
    }

    /** بيحلل نص JSON لقائمة. */
    public static JSONArray parseArray(String text) throws JSONException {
        return new JSONArray(text == null ? "[]" : text);
    }

    /** هل النص ده JSON سليم (قاموس أو قائمة)؟ */
    public static boolean isValid(String text) {
        if (text == null) return false;
        String trimmed = text.trim();
        try {
            if (trimmed.startsWith("{")) { new JSONObject(trimmed); return true; }
            if (trimmed.startsWith("[")) { new JSONArray(trimmed); return true; }
        } catch (JSONException e) {
            return false;
        }
        return false;
    }

    // قراءة آمنة بقيم افتراضية — مش بترمي أبداً.
    public static String text(JSONObject obj, String key, String fallback) {
        if (obj == null || obj.isNull(key)) return fallback;
        return obj.optString(key, fallback);
    }

    public static double number(JSONObject obj, String key, double fallback) {
        if (obj == null || obj.isNull(key)) return fallback;
        return obj.optDouble(key, fallback);
    }

    public static boolean bool(JSONObject obj, String key, boolean fallback) {
        if (obj == null || obj.isNull(key)) return fallback;
        return obj.optBoolean(key, fallback);
    }

    /** قراءة متداخلة بمسار منقط، مثال: path(obj, "current.temperature_2m"). */
    public static Object path(JSONObject obj, String dottedPath) {
        if (obj == null || dottedPath == null) return null;
        Object current = obj;
        for (String part : dottedPath.split("\\.")) {
            if (current instanceof JSONObject) {
                current = ((JSONObject) current).opt(part);
            } else if (current instanceof JSONArray) {
                try {
                    current = ((JSONArray) current).opt(Integer.parseInt(part));
                } catch (NumberFormatException e) {
                    return null;
                }
            } else {
                return null;
            }
            if (current == null || current == JSONObject.NULL) return null;
        }
        return current;
    }

    /** JSONObject -> Map متداخلة (قيمها String/Double/Boolean/Map/List/null). */
    public static Map<String, Object> toMap(JSONObject obj) {
        Map<String, Object> map = new LinkedHashMap<>();
        if (obj == null) return map;
        Iterator<String> keys = obj.keys();
        while (keys.hasNext()) {
            String key = keys.next();
            map.put(key, unwrap(obj.opt(key)));
        }
        return map;
    }

    /** JSONArray -> List متداخلة. */
    public static List<Object> toList(JSONArray array) {
        List<Object> list = new ArrayList<>();
        if (array == null) return list;
        for (int i = 0; i < array.length(); i++) {
            list.add(unwrap(array.opt(i)));
        }
        return list;
    }

    private static Object unwrap(Object value) {
        if (value == null || value == JSONObject.NULL) return null;
        if (value instanceof JSONObject) return toMap((JSONObject) value);
        if (value instanceof JSONArray) return toList((JSONArray) value);
        if (value instanceof Number && !(value instanceof Double)) {
            return ((Number) value).doubleValue();
        }
        return value;
    }

    /** Map/List/قيم بسيطة -> نص JSON (لإرساله في POST). */
    public static String stringify(Object value) throws JSONException {
        if (value instanceof Map) return new JSONObject(wrapMap((Map<?, ?>) value)).toString();
        if (value instanceof List) return new JSONArray(wrapList((List<?>) value)).toString();
        if (value == null) return "null";
        return JSONObject.quote(String.valueOf(value));
    }

    private static Map<String, Object> wrapMap(Map<?, ?> map) {
        Map<String, Object> out = new LinkedHashMap<>();
        for (Map.Entry<?, ?> entry : map.entrySet()) {
            out.put(String.valueOf(entry.getKey()), wrap(entry.getValue()));
        }
        return out;
    }

    private static List<Object> wrapList(List<?> list) {
        List<Object> out = new ArrayList<>();
        for (Object item : list) out.add(wrap(item));
        return out;
    }

    private static Object wrap(Object value) {
        if (value == null) return JSONObject.NULL;
        if (value instanceof Map) return new JSONObject(wrapMap((Map<?, ?>) value));
        if (value instanceof List) return new JSONArray(wrapList((List<?>) value));
        return value;
    }
}
