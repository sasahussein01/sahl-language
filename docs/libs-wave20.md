# مكتبات وتبعيات — موجة 20

## إعدادات جاهزة (presets) كاملة

`python3 sahlc.py deps --presets` بيعرض الكل، والتطبيق
`deps <project> --preset <name>` بيعدل `sahl.json` بس (التنزيل
خطوة صريحة `--fetch`، حصة النت قرار المستخدم):

| preset | إحداثيات مثبّتة مجرّبة | حجم تقريبي |
|---|---|---|
| `lottie` | `com.airbnb.android:lottie:6.5.2` | ~0.4MB |
| `media3` | `media3-exoplayer` + `media3-ui` ‏1.11.2 | ~1.5MB |
| `camerax` | 4 وحدات camera ‏1.7.0 + lifecycle + tracing-ktx | ~2.0MB |
| `room` | `androidx.room:room-runtime:2.8.5` | ~0.6MB |
| `workmanager` (جديد) | `androidx.work:work-runtime:2.12.0` | ~0.6MB |
| `gecko` (جديد) | `geckoview-arm64-v8a:162.0.20261218144139` + مستودع Mozilla | ~94MB |

`gecko` بيضيف كمان `abiFilters: ["arm64-v8a"]` وصلاحية
`انترنت` تلقائياً (دمج اتحادي؛ تعارض abiFilters صريح بيقف
بخطأ عربي بدل تغيير صامت). الحجم التقريبي للمكتبة نفسها؛
التبعيات المتعدية بتكبر الـAPK أكتر — قيس بعد البناء
(مثال: Room+WorkManager معاً = APK ‏2.92MB بـ39 مكتبة مربوطة
7.73MB AAR/JAR قبل الضغط، `examples/wave20-showcase`).

الجسور العربية فوق المكتبات زي ما هي: `متحرك` (Lottie)،
`مشغل_احترافي` (Media3)، `كاميرا_احترافية` (CameraX)،
`قاعدة_روم` (Room)، `عمل_وورك` (WorkManager)،
`متصفح_جيكو` (GeckoView) — كل جسر بيُزرع بس لو مستخدم
وتبعياته مربوطة فعلاً، وإلا خطأ عربي بالإحداثيات بالظبط.

## تداخل جافا مكتوب النوع (typed Java interop)

أي مكتبة مربوطة (أو صنف أندرويد/JDK) تقدر تناديها من سهل
مباشرة من غير كتابة Java — بالانعكاس في `SahlJava`:

```sahl
متغير م = صنف_جافا("java.lang.Math")
اطبع جافا_ثابت("java.lang.Math", "max", [3, 7])               # استنتاج
اطبع جافا_ثابت_مكتوب("java.lang.Math", "max",
                      ["long", "long"], [3, 7])               # موقّع صريح
متغير ق = جافا_انشئ("java.util.ArrayList", [])
جافا_نادي(ق, "add", ["سهل"])
اطبع جافا_نادي(ق, "size", [])
اطبع جافا_حقل("androidx.work.WorkRequest",
               "DEFAULT_BACKOFF_DELAY_MILLIS")                 # من المكتبة
اطبع كتالوج_جافا("androidx.room.Room")["دوال"]                # اكتشاف API
اطبع جافا_نوع(ق)          # java.util.ArrayList
اطبع جافا_هل_من(ق, "java.util.List")
```

- الصورة المكتوبة (`*_مكتوب`) بتاخد قائمة أنواع صريحة
  (`"long"`، `"java.lang.String"`، `"java.lang.Object[]"`،
  أو مختصرات `نص/رقم/منطقي/قائمة/قاموس/كائن`) فمفيش غموض
  overload أبداً؛ الاستنتاج بيختار أنسب overload بدرجات
  تحويل وبيقف بخطأ عربي لو غامض فعلاً.
- تحويل القيم: رقم سهل ↔ بدائيات/مغلّفات، نص/منطقي زي ما
  هم، قائمة سهل → مصفوفة/`List`، قاموس → `Map`، والراجع
  العكس (مصفوفات/مجموعات/خرائط بترجع قائمة/قاموس سهل)؛
  أي كائن تاني مقبض معتم يعدي لنداءات تانية.
- فحص دلالي: اسم صنف/دالة/نوع حرفي غلط = خطأ عربي وقت
  `check` قبل البناء. المفسر بيتحقق ويرجع
  `غير_متاح_في_المفسر` (مفيش JVM جواه) — التنفيذ في APK.
- حدود صريحة: الأصناف والدوال العامة بس؛ دوال سهل بتتحول
  callback لواجهات SAM بس (موجة 33، `رد_جافا` + تلقائي،
  `docs/release-sam-wave33.md`)؛ أصناف تنفيذ
  العمليات/الانعكاس (`Runtime`/`ProcessBuilder`/`System`/
  `reflect.*`) ممنوعة. ده كود المطوّر نفسه بنفس قوة Java —
  مش صندوق رمل، والانعكاس أبطأ من النداء المباشر فمتستخدموش
  في حلقة ساخنة؛ الجسور العربية أسرع وأوضح لما موجودة.
- `release` بيربط تبعيات Maven من موجة 33 (كان حد قائم
  وقت الموجة دي) — `docs/release-sam-wave33.md`.

## برهان

`examples/wave20-showcase`: presets room+workmanager مطبقة
بالأمر نفسه، جسرا Room/WorkManager، وتداخل جافا على
`WorkRequest`/`Room`/`UUID`/`ArrayList`. APK
`dist/SahlWave20.apk` ‏2,993,554 بايت، dex فيه
`SahlJava`/`SahlRoom`/`SahlWork` وكلاسات المكتبة. برهان
بناء وفحص dex + JVM حقيقي ل`SahlJava` في الاختبارات —
مش برهان هاتف A72 ولا محاكي في الموجة دي.
