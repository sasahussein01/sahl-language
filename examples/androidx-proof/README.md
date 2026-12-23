# برهان أندرويد إكس — AndroidX bridges proof

مثال إثبات جسور AndroidX الحقيقية في سهل (wave5): أربعة جسور
مولّدة بتُزرع وقت البناء بس لما تبعياتها معلنة ومربوطة فعلاً من
Google Maven بإصدارات مثبّتة في `sahl.json`، وبصماتها مقفولة في
`sahl.lock.json`. استخدام أي جسر من غير تبعياته بيوقف البناء
برسالة عربية واضحة فيها الإحداثيات المطلوبة بالظبط.

| الجسر في سهل | المكتبة | التبعيات المثبّتة |
|---|---|---|
| `كاميرا_احترافية` + `التقط_صورة` + `بدل_كاميرا` + `كشاف_كاميرا` | CameraX 1.7.0 | `camera-core` + `camera-camera2` + `camera-lifecycle` + `camera-view` + `lifecycle-runtime:2.6.2` + `tracing-ktx:1.3.0` (محاذاة tracing) |
| `مشغل_احترافي` + `شغل_مشغل`/`اوقف_مشغل`/`قدم_مشغل`/`موضع_مشغل`/`مدة_مشغل`/`سرعة_مشغل`/`اقفل_مشغل` | Media3 1.11.2 | `media3-exoplayer` + `media3-ui` |
| `قاعدة_روم` + `روم_احفظ`/`روم_اقرا`/`روم_امسح`/`روم_الكل` | Room 2.8.5 | `room-runtime` بس |
| `عمل_وورك` + `عمل_وورك_دوري` + `الغ_وورك` | WorkManager 2.12.0 | `work-runtime` بس |

حدود صريحة:

- **Room من غير annotation processing**: سهل مفيهوش room-compiler،
  فمفيش DAO مولّد. `قاعدة_روم` كيان مفتاح/قيمة مولّد (`@Entity`)
  وجدول بيتنشأ يدوياً في `RoomOpenHelper.Delegate` وSQL صريح عبر
  `RoomDatabase`/`SupportSQLiteOpenHelper` الحقيقيين من
  room-runtime. القيم نصية.
- **WorkManager تنفيذه إشعار مولّد** (`SahlNotifyWorker`): العمل
  بيعدي موت العملية وإعادة التشغيل، بس كود سهل مش بيشتغل في
  الخلفية. الدوري أقل فترة 15 دقيقة (حد WorkManager).
- **CameraX**: الـActivity بتاعة سهل مش `LifecycleOwner`، فالجسر
  بيملك `LifecycleRegistry` خاص وبيتابعه من
  `ActivityLifecycleCallbacks`، وبيطلب صلاحية الكاميرا وبيستنى
  الموافقة. التصوير بيحفظ JPEG في `Pictures` الخاصة بالتطبيق
  ويرجع المسار لدالة الرد (أو نص فاضي لو فشل).
- **محاذاة tracing**: CameraX 1.7 بيجيب `tracing-android:1.3.0`
  وcamera-lifecycle/WorkManager بيجيبوا `tracing-ktx:1.2.0`،
  والاتنين فيهم نفس كلاسات `TraceKt` (تعارض capabilities بيتحل في
  Gradle بـ`.module` metadata اللي سهل مش بيقراه — الحل من POM
  بس). تثبيت `tracing-ktx:1.3.0` صراحة بيمنع تكرار الكلاسات.
- بناء `release` مش بيربط تبعيات Maven لسه: استخدام جسر هناك
  بيقف برسالة واضحة، والبناء العادي هو اللي بيربط.

```bash
# تنزيل صريح (مرة واحدة، بيستخدم شبكة) + قفل البصمات
python3 sahlc.py deps examples/androidx-proof --fetch
# بناء من الكاش (أوفلاين، من غير شبكة)
python3 sahlc.py build examples/androidx-proof \
  -o examples/androidx-proof/build/AndroidXProof.apk
# فحص أوفلاين (بيفحص الـAPK الحقيقي لو موجود)
python3 tests/test_androidx_bridges.py
```

النتيجة المقاسة (2026-12-23): الحل الكلي 86 مكتبة / 21.98MB
AAR/JAR وبصماتهم في `sahl.lock.json`، والـAPK الناتج
9,137,552 بايت (8.71MiB) في `build/AndroidXProof.apk` — مش في
`dist` لأنه فوق 2MB ومش للتسليم على حصة محدودة — فيه 3 ملفات dex
(21.63MB قبل الضغط) وكلاسات الجسور الأربعة والمكتبات نفسها
(`PreviewView`/`ExoPlayer`/`PlayerView`/`RoomDatabase`/
`WorkManager`/`SahlNotifyWorker`)، ومانيفست مدمج فيه
`InitializationProvider` + `WorkManagerInitializer` وخدمات
WorkManager وصلاحيات CAMERA/INTERNET/POST_NOTIFICATIONS،
و`apksigner verify` عدى (v2+v3). اللي لسه مش متثبت: تشغيله على
جهاز حقيقي (البرهان بناء وفحص dex/مانيفست/توقيع، مش تصوير
وتشغيل فيديو على موبايل).
