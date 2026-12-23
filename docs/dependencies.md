# التبعيات في سهل (dependencies)

المشروع من غير `dependencies` بيشتغل زي ما هو بالظبط — التبعيات
اختيارية بالكامل. لما تحتاج مكتبة أندرويد جاهزة، بتعلنها في
`sahl.json`، وسهل بيتحقق منها (إصدار مثبّت، ترخيص، حجم، أمان)،
وبيقفلها في `sahl.lock.json`، وبيبلغ عنها في `doctor`، و**بيربطها
فعلاً في الـAPK** وقت البناء: `classes.jar` من الـAAR (أو الـJAR)
في الـdex، وموارد الـAAR بتتدمج بـaapt2 مع توليد `R.java` لكل
مكتبة، ومانيفست المكتبات بيندمج (صلاحيات/مكونات/meta-data)،
وأصولها وملفاتها الـnative (`.so`) بتدخل الـAPK.

> مهم: سهل مبينزلش حاجة من الشبكة لوحده أبداً (حصة النت غالية).
> التنزيل لازم يكون صريح: `sahlc deps <project> --fetch` أو
> `sahlc build <project> --fetch-deps`. البناء العادي بيستخدم
> الكاش الأوفلاين بس، ولو تبعية ناقصة هيفشل برسالة واضحة بأمر
> التنزيل بدل ما ينزل لوحده. `--offline` بيأكد المنع صراحة.

## الإعلان في sahl.json

```json
{
  "name": "تطبيقي",
  "package": "com.mostafa.myapp",
  "entry": "src/main.sahl",
  "dependencies": [
    "com.google.android.material:material:1.12.0",
    {"name": "lottie", "version": "6.5.2"},
    {"group": "androidx.room", "artifact": "room-runtime",
     "version": "2.6.1", "scope": "implementation"},
    {"path": "libs/mylib.aar"},
    {"name": "shared", "path": "../shared-lib"},
    {"git": "https://github.com/example/lib.git", "ref": "v1.2.0"}
  ],
  "repositories": ["google()", "mavenCentral()"]
}
```

الأشكال المدعومة:

| الشكل | المعنى |
|---|---|
| `"group:artifact:version"` | Maven بإحداثيات كاملة |
| `{"name": "lottie", "version": "6.5.2"}` | اسم من كتالوج سهل (تحت) |
| `{"maven": "g:a:v"}` أو `{"group","artifact","version"}` | Maven بالقاموس |
| `{"path": "libs/x.aar"}` | ملف/مجلد محلي (`.aar`/`.jar`/`.sahl`/مجلد) |
| `{"git": "https://…", "ref": "v1.0"}` | مستودع git (إعلان مثبّت) |
| `{"room": "2.6.1"}` | شكل قاموسي مختصر للكل |

حقول اختيارية لكل تبعية: `scope` (`implementation` الافتراضي،
`api`، `compileOnly`، `runtimeOnly`، `testImplementation`،
`debugImplementation`، `releaseImplementation`)، و`license`
(الترخيص المعلن)، و`sha256` (بصمة متوقعة للملف المحلي).

## القواعد (أخطاء وتحذيرات)

أخطاء بتوقف `lock` و`doctor`:

- إصدار Maven مش مثبّت: `latest.release` أو `1.+` أو نطاق
  `[1.0,2.0)` — لازم رقم إصدار محدد بالظبط عشان البناء يتكرر
  بنفس النتيجة.
- تعارض: نفس المكتبة بإصدارين مختلفين.
- ملف محلي مش موجود، أو `sha256` معلن مش مطابق للمحتوى.
- رابط `http://` (مستودع أو git) — `https` بس.
- اسم كتالوج مش معروف، أو `scope` غلط.

تحذيرات (مش بتوقف، بس اقراها):

- إصدار `SNAPSHOT` (بيتغير تحت نفس الاسم).
- git من غير `ref`/`rev` (مش مثبّت)، أو `ref` شكله فرع بيتحرك.
  التثبيت الكامل: `"rev": "<commit كامل 40 hex>"`.
- ترخيص copyleft (`GPL`/`AGPL`/`MPL`…) أو ترخيص مش معروف، أو
  معلن مختلف عن المعروف في الكتالوج.
- حجم كبير: فوق ~10MB تحذير، وفوق ~50MB تحذير قوي (GeckoView).
- مسار محلي مطلق (مش هيشتغل على جهاز تاني).
- مفيش `sahl.lock.json`، أو تبعية مش في الكاش الأوفلاين.

## كتالوج المكتبات المعروفة

`python3 sahlc.py deps --catalog` بيطبع الجدول ده من الكود نفسه.
الأحجام تقريبية (حجم الـAAR وتبعياته المباشرة، بتختلف بالإصدار
والـABI) — للتنبيه قبل ما تكبّر الـAPK، مش قياس رسمي.

| الاسم | الإحداثيات | الترخيص | الحجم تقريباً |
|---|---|---|---|
| `material` | `com.google.android.material:material` | Apache-2.0 | ~2.5MB |
| `lottie` | `com.airbnb.android:lottie` | Apache-2.0 | ~0.4MB |
| `media3` / `exoplayer` | `androidx.media3:media3-exoplayer` | Apache-2.0 | ~1.5MB |
| `camerax` | `androidx.camera:camera-camera2` | Apache-2.0 | ~2MB |
| `room` | `androidx.room:room-runtime` | Apache-2.0 | ~0.6MB |
| `workmanager` | `androidx.work:work-runtime` | Apache-2.0 | ~0.6MB |
| `credentials` | `androidx.credentials:credentials` | Apache-2.0 | ~0.3MB |
| `geckoview` | `org.mozilla.geckoview:geckoview` | MPL-2.0 | ~90MB |

ملاحظات سريعة: وحدات media3/CameraX/Room منفصلة — ضيف اللي
محتاجه بس. `room-compiler` وقت بناء بس. Credential Manager غالباً
محتاج خدمات جوجل على الجهاز. GeckoView محرك فايرفوكس كامل: حجم
ضخم لكل ABI وترخيص MPL-2.0 — متضيفوش إلا لو WebView مش مكفي
فعلاً. إحداثيات ExoPlayer القديمة
(`com.google.android.exoplayer`) متوقفة، استخدم media3.

قبل ما تثبّت أي إصدار، اتأكد إنه موجود فعلاً في مستودعه
(Google Maven لـ AndroidX/Material، وMaven Central لـ Lottie).
وقت `--fetch` سهل بيتحقق من وجوده فعلاً وبيفشل برسالة واضحة لو
مش موجود في أي مستودع.

## التنزيل والربط (fetch + link)

```bash
python3 sahlc.py deps myapp --fetch    # تنزيل صريح + قفل البصمات
python3 sahlc.py build myapp -o app.apk            # من الكاش (أوفلاين)
python3 sahlc.py build myapp -o app.apk --fetch-deps  # ينزل الناقص الأول
python3 sahlc.py deps myapp            # عرض/فحص من غير شبكة
python3 sahlc.py lock myapp            # قفل من الكاش الحالي، من غير شبكة
python3 sahlc.py doctor myapp          # بيشمل فحص التبعيات والقفل والكاش
```

المستودعات: اللي في `repositories` الأول (تقدر تكتب `google()` و
`mavenCentral()` أو روابط https كاملة زي
`https://maven.mozilla.org/maven2`)، وبعدين الافتراضي
google() ثم mavenCentral().

الحل المتعدي (transitive) من ملفات POM: سهل بيقرأ POM كل مكتبة
(مع parent POM و`dependencyManagement` وBOM `import` وخصائص
`${...}` و`exclusions`) وبيجيب تبعياتها `compile`/`runtime`،
وبيتخطى `optional` و`test`/`provided`/`system`. تعارض الإصدارات:
المباشر المثبّت منك بيكسب دايماً، وبين المتعديات الأعلى بيكسب
(زي Gradle) مع تحذير. إصدار نطاقي (`[1.0,2.0)`) في متعدية بيتحذر
ويتخطى — ثبته صراحة في `sahl.json` لو محتاجه.

الـscopes وقت الربط: `implementation`/`api` compile+runtime،
`compileOnly` على compile classpath بس (مش في الـdex)،
`runtimeOnly` في الـdex بس، `testImplementation` بره الـAPK خالص،
و`debug`/`releaseImplementation` الاتنين بيدخلوا (مفيش build types
منفصلة لسه).

الربط في الـAPK لكل مكتبة runtime:

- AAR: بيتفك (بحماية zip-slip) و`classes.jar` + `libs/*.jar`
  بيروحوا d8 مع كلاسات التطبيق (multidex تلقائي لو لزم)، و`res/`
  بيتحول aapt2 compile وبعدين link واحد مع موارد التطبيق
  (`--auto-add-overlay` + `--extra-packages` لتوليد `R.java` لكل
  باكدج مكتبة)، و`assets/` و`jni/<abi>/*.so` (لـ`lib/<abi>/`)
  بيدخلوا الـAPK. تقدر تقيد الـABI بـ`"abiFilters": ["arm64-v8a"]`
  في `sahl.json` عشان متشيلش كل المعماريات.
- JAR: بيروح d8 مباشرة.
- دمج المانيفست: `uses-permission` و`permission` و`uses-feature`
  و`queries` وعناصر `application` (activity/service/receiver/
  provider/meta-data) من المكتبات بتندمج، مع تبديل
  `${applicationId}` باسم باكدج تطبيقك وتأهيل أسماء المكونات
  النسبية. خصائص `application` نفسها (theme/label) من المكتبة
  بتتجاهل، و`tools:node` مش مدعومة.

مثال شغال: `examples/lottie-proof` — مكتبة Lottie الرسمية
`com.airbnb.android:lottie:6.5.2` من Maven Central وتبعياتها
المتعدية (AppCompat وKotlin stdlib وغيرهم، 44 مكتبة) من Google
Maven، ومكوّن `متحرك "success"` بيشتغل بيها هي (جسر مولّد بيحمل
`assets/lottie/success.json` بـ`LottieAnimationView`) بدل المشغل
المبسط المدمج اللي بيشتغل لما مفيش تبعية Lottie معلنة. من غير
تبعية معلنة، `متحرك` زي ما هو بالظبط.

## القفل sahl.lock.json

القفل بيسجل لكل تبعية مباشرة: النوع، الإحداثيات/المسار/الرابط،
الإصدار أو `ref`/`rev`، الترخيص، الحجم التقريبي، وللملفات
المنزلة فعلاً (Maven أو محلي) بصمة `sha256` وحجمها الفعلي
والمستودع والرابط اللي جت منه، زائد قائمة `resolved` بكل
المكتبات المتعدية المحلولة وبصماتها. القفل حتمي (مرتب ومن غير
طابع زمني): نفس المدخلات = نفس الملف.

التحقق: البناء الأوفلاين و`doctor` بيقارنوا بصمة ملف الكاش
بالقفل وبالـ`sha256` المعلن اختيارياً في `sahl.json` — أي اختلاف
بيوقف الربط (ملف متبدل أو مصدر متغير). `--fetch` الصريح هو اللي
بيحدث البصمات في القفل، مع تحذير لو بصمة اتغيرت عن قفل قديم.
بعد أي تعديل مقصود في التبعيات: `deps --fetch` من جديد، واحفظ
القفل مع المشروع في git.

## الكاش الأوفلاين

ترتيب البحث عن مجلد الكاش:

1. `$SAHL_CACHE_DIR/deps` لو المتغير مضبوط.
2. `<project>/.sahl/cache/deps`
3. `~/.cache/sahl/deps` (أو `$XDG_CACHE_HOME/sahl/deps`)

الترتيب جوه الكاش:
`<group>/<artifact>/<version>/<artifact>-<version>.aar|.jar`
(وجنبه `.pom` و`.json` فيه المصدر والبصمة). `deps` و`doctor`
بيبلغوا لكل تبعية Maven هي موجودة في الكاش ولا ناقصة. حد حجم
الملف الواحد وقت التنزيل `SAHL_MAX_DEP_MB` (افتراضي 200MB) —
بيحميك من تنزيل مكتبة عملاقة بالغلط.

## GeckoView: برهان حقيقي (اتنزل واتبنى، 2026-12-23)

`examples/gecko-proof` برهان كامل: تبعية
`org.mozilla.geckoview:geckoview-arm64-v8a:162.0.20261218144139`
مثبّتة من `https://maven.mozilla.org/maven2` (+ تبعياتها المتعدية من
Google Maven/Maven Central)، مع `"abiFilters": ["arm64-v8a"]`.
الـAAR الكامل `geckoview` حجمه 251MB (كل الـABIs) ونسخة arm64
لوحدها 89.66MB؛ الحل الكلي 54 مكتبة / 104.99MB وبصماتهم مقفولة في
`examples/gecko-proof/sahl.lock.json`. مكوّن
`متصفح_جيكو("https://example.com")` بيولد جسر
`com.sahl.deps.SahlGecko` (GeckoRuntime مشترك + GeckoSession +
GeckoView + `loadUri`، و`افتح_في_جيكو`/`رجوع_جيكو`/`تقدم_جيكو`/
`حدث_جيكو`)؛ استخدامه من غير التبعية بيوقف البناء برسالة عربية
واضحة. الـAPK الناتج 99,026,519 بايت (94.4MiB) في
`examples/gecko-proof/build/GeckoProof.apk` — مش في `dist` ومش
للتسليم على حصة محدودة — فيه dexين (15.83MB) و15 ملف `.so`
arm64 بس (منهم `libxul.so`) و`assets/omni.ja`، و`apksigner verify`
عدى (v2+v3). اللي لسه مش متثبت: تشغيله على جهاز حقيقي (البرهان
بناء وفحص dex/native/توقيع، مش فتح صفحة على موبايل).

ملحوظتين اتعلموا بالتجربة: (1) d8 بتاع build-tools 34 (R8 8.2)
بيقع NPE على classfiles GeckoView 162 وAndroidX core 1.19 وmedia3
1.11، فحط `r8.jar` حديث (اتجرب 9.6.3 من Google Maven) في
`.toolchain/r8-<version>.jar` أو `$SAHL_R8_JAR` والمترجم بيفضله
لـd8/R8 تلقائياً. (2) الـdex والأصول والـ`.so` بيتحزموا مضغوطين
(DEFLATED)؛ من غير الضغط الـAPK ده كان 206MB بدل 94.4MiB.
الترخيص MPL-2.0 — راجع التزاماته قبل النشر. والمتصفح الخفيف
الافتراضي لسه `متصفح` (WebView مدمج من غير أي زيادة حجم).

## حدود صريحة

- الحل من POM بس، مش Gradle module metadata (`.module`):
  مكتبات الـvariants بتاعتها في `.module` بس (KMP، GeckoView)
  ممكن تحتاج إحداثيات الـvariant الصريحة بدل الاسم العام.
- مفيش shrinking/obfuscation (R8/ProGuard) لسه: كل كلاسات
  المكتبات بتدخل الـdex زي ما هي، فمكتبة بتبعيات متعدية كبيرة
  (زي Lottie+AppCompat+Kotlin) بتكبر الـAPK بجد — شوف تقرير
  الحجم اللي البناء بيطبعه و`build-report.json`.
- مفيش annotation processing: مكتبات محتاجة codegen وقت البناء
  (Room compiler، Hilt) مش هتشتغل بمجرد الربط.
- أحجام الكتالوج تقديرات تنبيه، والتراخيص للمعروف بس — أي مكتبة
  بره الكتالوج راجع ترخيصها وحجمها من مصدرها وضيف `license`.
- git إعلان وتثبيت بس: الجلب الفعلي يدوي أو في CI، وبعدين اربط
  الـAAR/JAR كتبعية محلية (`path`).
- الربط اتثبت ببناء APK وفحص dex/موارد/مانيفست، مش بتشغيل على
  جهاز حقيقي — جرب على موبايلك قبل ما تعتمد على مكتبة جديدة.
