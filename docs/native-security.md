# الناتيف والأمان — Native (JNI) + Security

## ناتيف C عبر JNI

حط كود C في `native/` واعلنه في `sahl.json`:

```json
"native": {
  "library": "sahlnative",
  "sources": ["native/math.c"],
  "functions": ["add", "mul"],
  "abi": ["arm64-v8a"]
}
```

اتفاقية الدالة: `double name(double a, double b)`. المترجم بيولد
جسر JNI (`sahl_native_bridge.c` في مجلد البناء) بيوزع بالاسم،
ومن سهل:

```
متغير مجموع = ناتيف("add", 20, 22)   # 42
متغير اسم = مكتبة_ناتيف()             # "sahlnative"
```

الـ`.so` بيتحزم في الـAPK تحت `lib/<abi>/lib<library>.so`.
المفسر مايقدرش ينادي ناتيف وبيرجع خطأ عربي صريح — الناتيف
بيشتغل في الـAPK بس. دالة مش معلنة في `functions` بترمي
استثناء عربي وقت التشغيل.

### التجميع بصراحة

- **مع Android NDK** (في `.toolchain/ndk*` أو
  `.toolchain/android-sdk/ndk/*` أو `ANDROID_NDK_HOME`): بيستخدم
  clang الـNDK بـlibc وlibc++ كاملين، وC++ مدعوم.
- **من غير NDK**: بيقع على clang المضيف cross-compile
  freestanding (`-nostdlib` + `jni.h` من JDK الـ`.toolchain`).
  بيطلع `.so` arm64 حقيقي، بس كود الـC ماينفعش يستخدم libc
  (stdio/malloc/string.h...) ولا C++ — لو حصل، البناء بيفشل
  برسالة عربية بدل ما يطلع `.so` مكسور. على الجهاز الحالي
  مفيش NDK، فمثال `examples/native-proof` اتبنى بالـfallback
  ده واتحقق منه (ELF AArch64 + رمز JNI + dex)، بس لسه
  ماتجربش على هاتف فعلي.

## تخزين آمن

```
احفظ_آمن("رمز", "قيمة سرية")
متغير ق = اقرا_آمن("رمز", "افتراضي")
امسح_آمن("رمز")
```

القيمة بتتشفر AES-256-GCM بمفتاح جوه **AndroidKeyStore**
(المفتاح مايطلعش بره الهاتف) وبتتخزن `Base64(IV||ciphertext)`
في SharedPreferences خاصة — نفس فكرة EncryptedSharedPreferences
من غير مكتبة خارجية. قيمة اتعدلت أو مفتاح اتغير = خطأ عربي
صريح بدل بيانات غلط. في المفسر التخزين ذاكرة مؤقتة بس
(مش مشفر) للتجربة.

## تثبيت الشهادة (Certificate Pinning)

```json
"security": {
  "certificate_pinning": {
    "api.example.com": ["sha256/<base64 بصمة المفتاح العام>"],
    "*.example.org": ["sha256/...", "sha256/..."]
  }
}
```

البصمة هي SHA-256 لمفتاح الشهادة العام (SPKI) بـbase64، نفس
شكل OkHttp. بتتفحص جوه الـTLS handshake قبل أي بيانات ما
تتبعت، فوق فحص النظام الافتراضي، وبتسري على `اجلب_رابط`
و`طلب_ويب`/`اجلب_جيسون`/`ارسل_جيسون`. مضيف من غير بصمات
معلنة بيعدي بفحص النظام العادي. بصمة غلط الشكل أو مضيف غلط
بيفشلوا وقت قراءة `sahl.json`.

## SBOM

```bash
python3 sahlc.py sbom myapp            # بيكتب myapp/sbom.cdx.json
python3 sahlc.py sbom myapp -o out.json
```

قائمة مكونات **CycloneDX 1.5**: التبعيات المباشرة من
`sahl.json` (purl Maven + ترخيص)، المتعدية وبصمات SHA-256 من
`sahl.lock.json` لو موجود، ومكوّن للمكتبة الناتيف ببصمات
مصادرها. من غير شبكة ومن غير تنزيل.

## مثال إثبات

`examples/native-proof`: كود C (`add/mul/hypot2`) + تخزين آمن
+ إعداد تثبيت شهادة (بصمة placeholder لمضيف مثالي — بدّلها
ببصمة خادمك الحقيقية قبل أي استخدام فعلي).

```bash
python3 sahlc.py build examples/native-proof \
  -o examples/native-proof/NativeProof.apk
python3 tests/test_native_security.py
```

## تعميق موجة 25

توقيعات مكتوبة النوع (صحيح/طويل/منطقي/نص/مصفوفة_عدد/رد_نداء/
فارغ) فوق الشكل القديم، تحقق قبل النداء، رد نداء سهل متزامن
من C، استعلام `هل_ناتيف_محمل`/`دوال_ناتيف`/`معلومات_ناتيف`،
وتحصين تجميع وتحقق ELF/رموز: `docs/native-wave25.md`.

## تعميق موجة 22

تخزين مؤقت بمهلة وتدوير مفتاح، تشفير نص بكلمة سر، JWT،
صرامة إعدادات التثبيت، وتعتيم/بوابات إصدار: `docs/security-wave22.md`.
