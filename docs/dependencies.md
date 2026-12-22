# التبعيات في سهل (dependencies)

المشروع من غير `dependencies` بيشتغل زي ما هو بالظبط — التبعيات
اختيارية بالكامل. لما تحتاج مكتبة أندرويد جاهزة، بتعلنها في
`sahl.json`، وسهل بيتحقق منها (إصدار مثبّت، ترخيص، حجم، أمان)،
وبيقفلها في `sahl.lock.json`، وبيبلغ عنها في `doctor`.

> مهم: سهل مبينزلش حاجة من الشبكة لوحده أبداً. الإعلان والقفل
> والفحص محليين، والكاش الأوفلاين بيقرأ اللي موجود عندك بس.
> ربط التبعية ببناء الـAPK نفسه خطوة بناء لاحقة — لحد ما تتوصل،
> التبعية إعلان موثّق ومتحقق منه، مش كود بيتحزم تلقائياً.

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
  "repositories": ["https://dl.google.com/dl/android/maven2"]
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
(Google Maven لـ AndroidX/Material، وMaven Central لـ Lottie) —
سهل بيتحقق من الصيغة والتثبيت، مش من وجود الإصدار على الشبكة.

## القفل sahl.lock.json

```bash
python3 sahlc.py lock myapp    # يكتب sahl.lock.json
python3 sahlc.py deps myapp    # يعرض التبعيات والترخيص والحجم والكاش
python3 sahlc.py doctor myapp  # بيشمل فحص التبعيات والقفل والكاش
```

القفل بيسجل لكل تبعية: النوع، الإحداثيات/المسار/الرابط، الإصدار
أو `ref`/`rev`، الترخيص، الحجم التقريبي، وللملفات المحلية بصمة
`sha256` وحجمها الفعلي. القفل حتمي (مرتب ومن غير طابع زمني):
نفس المدخلات = نفس الملف. `doctor` بيقارن `sahl.json` بالقفل
وبيبلغ لو إصدار اتغير، أو تبعية اتضافت/اتشالت، أو ملف محلي
اتعدل بعد القفل. بعد أي تعديل مقصود: `sahlc.py lock` من جديد،
واحفظ القفل مع المشروع في git.

## الكاش الأوفلاين

ترتيب البحث عن مجلد الكاش:

1. `$SAHL_CACHE_DIR/deps` لو المتغير مضبوط.
2. `<project>/.sahl/cache/deps`
3. `~/.cache/sahl/deps` (أو `$XDG_CACHE_HOME/sahl/deps`)

الترتيب جوه الكاش:
`<group>/<artifact>/<version>/<artifact>-<version>.aar|.jar`

`deps` و`doctor` بيبلغوا لكل تبعية Maven هي موجودة في الكاش ولا
ناقصة. سهل مبينزلش الناقص لوحده — لو البناء هيتم أوفلاين، حط
الملفات في الكاش بنفسك (أو من بناء سابق) قبلها.

## حدود صريحة

- مفيش تنزيل شبكة، ومفيش حل تبعيات متعدية (transitive) هنا:
  اللي بتعلنه هو اللي بيتقفل. التبعيات المتعدية مسؤولية أداة
  البناء لما تتوصل.
- التبعية المعلنة مش بتتحزم في الـAPK تلقائياً لسه؛
  `sahl_lang.deps.gradle_lines()` بيجهز سطور Gradle
  (`implementation("g:a:v")`) لخطوة الربط.
- أحجام الكتالوج تقديرات تنبيه، والتراخيص للمعروف بس — أي مكتبة
  بره الكتالوج راجع ترخيصها وحجمها من مصدرها وضيف `license`.
- git إعلان وتثبيت بس: الجلب الفعلي يدوي أو في CI.
