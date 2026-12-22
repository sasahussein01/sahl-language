package com.sahl.integrations;

import org.json.JSONObject;

import java.util.Locale;

/**
 * SahlWeather — طقس حقيقي من Open-Meteo (https://open-meteo.com).
 * مفيش أي مكتبة خارجية؛ بيستخدم SahlNet + SahlJson.
 *
 * الحالة: شغال دلوقتي (مترجم ضد android.jar؛ الرد اتحقق من شكله
 *   من توثيق Open-Meteo، والطلب الحي محتاج إنترنت على الجهاز).
 * الصلاحية: android.permission.INTERNET (في سهل: صلاحية "انترنت").
 *   لو هتستخدم موقع المستخدم نفسه ضيف صلاحية "موقع" كمان.
 * مفتاح API: مفيش للاستخدام غير التجاري (حد 10,000 طلب/يوم).
 *   الاستخدام التجاري محتاج خطة مدفوعة من Open-Meteo.
 * الترخيص: البيانات CC BY 4.0 — لازم تنسبها: "بيانات الطقس من Open-Meteo.com"
 *   (الثابت ATTRIBUTION جاهز للعرض في الواجهة).
 */
public final class SahlWeather {

    private SahlWeather() {}

    public static final String ATTRIBUTION = "بيانات الطقس من Open-Meteo.com";

    /** قراءة طقس حالية واحدة. */
    public static final class Weather {
        public final double temperatureC;
        public final double feelsLikeC;
        public final int humidityPercent;
        public final double windKmh;
        public final int weatherCode;
        public final boolean isDay;
        public final String time;

        public Weather(double temperatureC, double feelsLikeC, int humidityPercent,
                       double windKmh, int weatherCode, boolean isDay, String time) {
            this.temperatureC = temperatureC;
            this.feelsLikeC = feelsLikeC;
            this.humidityPercent = humidityPercent;
            this.windKmh = windKmh;
            this.weatherCode = weatherCode;
            this.isDay = isDay;
            this.time = time;
        }

        /** وصف عربي قصير لحالة الجو. */
        public String describe() {
            return describeCode(weatherCode);
        }
    }

    public interface Callback {
        void onWeather(Weather weather);
        void onError(Exception error);
    }

    /** رابط طلب الطقس الحالي لإحداثيات معينة (من غير مفتاح). */
    public static String buildUrl(double latitude, double longitude) {
        return String.format(Locale.US,
                "https://api.open-meteo.com/v1/forecast?latitude=%.4f&longitude=%.4f"
                        + "&current=temperature_2m,apparent_temperature,"
                        + "relative_humidity_2m,weather_code,wind_speed_10m,is_day"
                        + "&timezone=auto",
                latitude, longitude);
    }

    /** بيجيب الطقس الحالي في الخلفية ويرجع النتيجة على خيط الواجهة. */
    public static void fetchAsync(double latitude, double longitude,
                                  final Callback callback) {
        SahlNet.getAsync(buildUrl(latitude, longitude), new SahlNet.Callback() {
            @Override public void onResult(SahlNet.Result result) {
                if (!result.ok()) {
                    callback.onError(new IllegalStateException(
                            "Open-Meteo رد بـ HTTP " + result.status));
                    return;
                }
                try {
                    callback.onWeather(parse(result.body));
                } catch (Exception e) {
                    callback.onError(e);
                }
            }
            @Override public void onError(Exception error) {
                callback.onError(error);
            }
        });
    }

    /** بيحلل رد Open-Meteo JSON لقراءة طقس. */
    public static Weather parse(String json) throws Exception {
        JSONObject root = SahlJson.parseObject(json);
        JSONObject current = root.optJSONObject("current");
        if (current == null) {
            throw new IllegalStateException("رد Open-Meteo مفيهوش current");
        }
        return new Weather(
                SahlJson.number(current, "temperature_2m", 0),
                SahlJson.number(current, "apparent_temperature", 0),
                (int) Math.round(SahlJson.number(current, "relative_humidity_2m", 0)),
                SahlJson.number(current, "wind_speed_10m", 0),
                (int) Math.round(SahlJson.number(current, "weather_code", -1)),
                SahlJson.number(current, "is_day", 1) == 1,
                SahlJson.text(current, "time", ""));
    }

    /** أكواد WMO الرسمية اللي Open-Meteo بيستخدمها، بوصف عربي. */
    public static String describeCode(int code) {
        switch (code) {
            case 0: return "صافي";
            case 1: case 2: return "غائم جزئياً";
            case 3: return "غائم";
            case 45: case 48: return "ضباب";
            case 51: case 53: case 55: return "رذاذ";
            case 56: case 57: return "رذاذ متجمد";
            case 61: case 63: case 65: return "مطر";
            case 66: case 67: return "مطر متجمد";
            case 71: case 73: case 75: return "ثلج";
            case 77: return "حبيبات ثلج";
            case 80: case 81: case 82: return "زخات مطر";
            case 85: case 86: return "زخات ثلج";
            case 95: return "عاصفة رعدية";
            case 96: case 99: return "عاصفة رعدية مع برد";
            default: return "غير معروف";
        }
    }
}
