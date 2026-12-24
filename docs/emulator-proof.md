# برهان المحاكي — Emulator proof

سجل زمني لتشغيل تطبيقات سهل فعلياً على محاكي أندرويد وتوثيقها
بلقطات شاشة من المحاكي نفسه. ده برهان تشغيل على محاكي، مش برهان
تشغيل على هاتف حقيقي: الأزمنة هنا أزمنة محاكاة برمجية ومش ممثلة
لأي هاتف، والهاتف الحقيقي (Galaxy A72، أندرويد 14/15) لسه محتاج
تجربته بنفسه.

## بيئة المحاكي

- AVD اسمه `sahl`: أندرويد 28، x86_64، شاشة 720×1280، Google APIs.
- الجهاز المضيف من غير KVM، فالمحاكي بيشتغل بمحاكاة برمجية كاملة
  (TCG): `ANDROID_I_WANT_MY_TCG=yes` مع `-accel off`.
- إعدادات الإقلاع المستخدمة في الجولتين:
  `-gpu swiftshader_indirect -accel off -no-snapshot -no-boot-anim
  -cores 2 -memory 1536 -no-window -no-audio`
- الإقلاع البارد بياخد حوالي ربع ساعة (863 ثانية في جولة wave2).
  التثبيت والفتح تحت TCG أبطأ بكتير من أي هاتف حقيقي، وأي رقم
  زمني في الصفحة دي يوصف المحاكي ده بس.
- بعد الإقلاع ممكن `system_server` يتقتل مرة بالـ Watchdog لأن
  المحاكاة أبطأ من مهلته؛ بنستنى الاستقرار قبل التثبيت، وبنفحص
  `logcat` عن `FATAL EXCEPTION` لتطبيقات `com.mostafa.*` بعد ما
  نخلص، مش بنحسب أعطال إقلاع النظام على التطبيقات.

## الخط الزمني

### قبل 2026-12-23 — جولات أولى

اتثبتت واتفتحت واتصورت على نفس المحاكي تطبيقات: SahlPro
(`assets/emulator-sahlpro.png`،
`assets/emulator-sahlpro-counter.png`)، SahlStudio
(`assets/emulator-studio*.png`)، مصروفاتي
(`assets/emulator-expenses*.png`)، استوديو سهل برو
(`assets/emulator-devstudio-*.png`)، يومي بصفحاته الأولى
(`assets/emulator-yawmy-home.png`،
`assets/emulator-yawmy-expenses.png`،
`assets/emulator-yawmy-settings.png`)، ونور بالتصميم الهادي
(`assets/emulator-noor-calm-*.png`).

### 2026-12-23 حوالي 01:39–01:53 (القاهرة) — wave2

1. النسخة المعلقة القديمة من المحاكي: `adb shell` مبيردش حتى بعد
   90 ثانية رغم إن سجلها قال إن الإقلاع اكتمل — اتقتلت.
2. إعادة إقلاع headless بالإعدادات اللي فوق: الإقلاع اكتمل في
   **863 ثانية** (14.4 دقيقة).
3. بعد استقرار النظام: متصفح سهل اتثبت في 172 ثانية، Showcase في
   540 ثانية، يومي في 128 ثانية. الثلاثة اتفتحوا واتصوروا:
   `assets/emulator-browser-wave2.png`،
   `assets/emulator-showcase-wave2.png`،
   `assets/emulator-yawmy-wave2.png`.
4. مفيش `FATAL EXCEPTION` لأي تطبيق `com.mostafa.*` في logcat
   بعد الاستقرار. المحاكي اتقفل بعد التحقق لتحرير المعالج
   والذاكرة. التفاصيل والأرقام في `docs/benchmarks.md`.

### 2026-12-23 03:16 (القاهرة) — wave6، جولة برهان تانية

الهدف: تثبيت وفتح وتصوير أحدث نسخ release (موقعة + R8) من ستة
تطبيقات على نفس المحاكي، بما فيها التطبيقات الجديدة بنك/موسيقى/
خرائط، والضغط على زر تحليلات يومي لو أمكن، وفحص logcat عن
`FATAL EXCEPTION`.

النسخ المستهدفة (من `dist/release/`):

| التطبيق | الحزمة | APK | الحجم |
|---|---|---|---|
| بنك سهل | `com.mostafa.bank` | `SahlBank-release.apk` | 141KB |
| موسيقى سهل | `com.mostafa.music` | `SahlMusic-release.apk` | 137KB |
| خرائط سهل | `com.mostafa.mapsapp` | `SahlMaps-release.apk` | 173KB |
| معرض سهل | `com.mostafa.sahlshowcase` | `Showcase-release.apk` | 109KB |
| متصفح سهل | `com.mostafa.sahlbrowser` | `SahlBrowser-release.apk` | 165KB |
| يومي | `com.mostafa.yawmy` | `Yawmy-release.apk` | 161KB |

اللقطات المستهدفة: `assets/emulator-bank-wave6.png`،
`assets/emulator-music-wave6.png`،
`assets/emulator-maps-wave6.png`،
`assets/emulator-showcase-wave6.png`،
`assets/emulator-browser-wave6.png`،
`assets/emulator-yawmy-wave6.png`، ولو نجح الضغط على التحليلات
`assets/emulator-yawmy-analytics-wave6.png`.

<!-- wave6-results: الجولة دي ماكملتش (الوكيل وقف/اتعاد تشغيله)،
     واتعملت إعادة المحاولة في wave7 تحت بنفس التطبيقات + game2. -->

### 2026-12-23 04:03–05:08 (القاهرة) — wave7، إعادة محاولة

الإقلاع بنفس وصفة TCG اللي فوق: `sys.boot_completed=1` بعد
**188 ثانية** (بيانات مستخدم دافية من جولات قبلها، مش إقلاع
بارد). بعد الإقلاع خدمة `package`/`activity` اختفت ورجعت كذا
مرة (Watchdog قتل `system_server` تحت بطء المحاكاة، وتثبيت بنك
فشل مرة بـ`Can't find service: package` ومرة بـ`Broken pipe`)؛
بعد حوالي 6 دقائق هدوء من غير أوامر adb استقر النظام وكملت
الجولة. التثبيتات والفتح والتصوير فعلياً على المحاكي، وكل لقطة
اتفتحت واتشافت.

| التطبيق | APK | التثبيت | الفتح | اللقطة | النتيجة |
|---|---|---|---|---|---|
| بنك سهل `com.mostafa.bank` | `dist/release/SahlBank-release.apk` 141KB | نجح 599ث | واجهة الحساب المقفل ظهرت | `assets/emulator-bank-wave7.png` | ناجح |
| موسيقى سهل `com.mostafa.music` | `dist/release/SahlMusic-release.apk` 137KB | نجح 181ث | **انهار عند الفتح مرتين** | `assets/emulator-music-wave7.png` (اللانشر بعد الانهيار) | فاشل |
| خرائط سهل `com.mostafa.mapsapp` | `dist/release/SahlMaps-release.apk` 173KB | نجح 68ث | Displayed +17.5ث | `assets/emulator-maps-wave7.png` | ناجح واجهة، الخريطة المدمجة على صفحة أوفلاين (المحاكي من غير شبكة) |
| معرض سهل `com.mostafa.sahlshowcase` | `dist/release/Showcase-release.apk` 109KB | نجح 43ث بعد حذف النسخة القديمة | Displayed +8.6ث | `assets/emulator-showcase-wave7.png` | ناجح |
| متصفح سهل `com.mostafa.sahlbrowser` | `dist/release/SahlBrowser-release.apk` 165KB | نجح 14ث بعد حذف النسخة القديمة | Displayed +18.2ث | `assets/emulator-browser-wave7.png` | ناجح واجهة وشريط عنوان، الصفحة فاضية لعدم وجود شبكة |
| يومي `com.mostafa.yawmy` | `dist/release/Yawmy-release.apk` 161KB | نجح 17ث بعد حذف النسخة القديمة | Displayed +12.0ث | `assets/emulator-yawmy-wave7.png` | ناجح |
| صياد النجوم 2 `com.mostafa.sahlgame2` | `examples/game2/build/StarCatcher2.apk` 201KB (موجود جاهز، المصادر أقدم منه فماتبناش من جديد) | نجح 56ث | Displayed +10.2ث | `assets/emulator-game2-wave7.png` (شاشة «خلصت الجولة»، النقاط 20) | ناجح |

ملاحظات صريحة:

- **موسيقى سهل بينهار**: `FATAL EXCEPTION: main` في
  `com.mostafa.music` مرتين (فتحتين منفصلتين) برسالة
  `مفيش عنصر «اسم_المقطع» هنا` من `MainActivity.onCreate`.
  التثبيت نجح، الفتح لأ. دي علة حقيقية في نسخة release دي
  محتاجة إصلاح وإعادة بناء وبرهان، مش علة محاكي.
- معرض/متصفح/يومي كانوا متثبتين قبل كده بتوقيع مختلف، فأول
  تثبيت release فشل `INSTALL_FAILED_UPDATE_INCOMPATIBLE`؛
  اتحذفت النسخ القديمة واتثبتت نسخ release واتصورت هي، مش
  القديمة.
- خرائط أول لقطة كانت فاضية لأن التطبيق اتقفل قبل ما يرسم
  (WebView بطيء تحت TCG)؛ اتفتح تاني واتصور بعد انتظار أطول.
- فحص logcat على مرحلتين: `FATAL EXCEPTION` واحد في كل مرحلة،
  والاتنين بتوع موسيقى سهل فوق. مفيش FATAL لأي تطبيق
  `com.mostafa.*` تاني من السبعة.
- المحاكي اتقفل بعد الجولة لتحرير المعالج والذاكرة.

### 2026-12-24 حوالي 04:13–04:50 (القاهرة) — موجة 21 ألعاب/وسائط

`dist/SahlWave21.apk` (437KB) اتثبت واتفتح على نفس المحاكي
(أندرويد 28، TCG؛ الإقلاع 185 ثانية المرة دي، والتثبيت نفسه
أخد دقائق وردّ broken pipe رغم إن الحزمة اتثبتت فعلاً).
اللقطة `assets/emulator-wave21-game.png` بتوري صفحة اللعب
شغالة: كيان نجمة وكرة واقعين على الأرض، بلاطات، قوس تقدم،
مضلع، سبرايت مقطوع بيتبدل إطاره، مستطيل مدوّر وتدرج. لمس
اللوحة بالسحب زوّد النقاط لـ1 (مسار اللمس واللحن اتنادى).
مفيش FATAL للتطبيق، والعملية فضلت حية. صفحة OpenGL
(«ثلاثي») متصورتش: ضغطة شريط التنقل مبدّلتش الصفحة على
المحاكي البطيء رغم إحداثيات uiautomator، فبرهان OpenGL
بناء/dex بس لحد دلوقتي، مش لقطة. المحاكي اتقفل بعد الجولة.

### 2026-12-24 حوالي 06:10–06:23 (القاهرة) — موجة 23 ذكاء/ويب

`dist/SahlWave23.apk` (449KB) اتثبت واتفتح على نفس المحاكي
(أندرويد 28، TCG). اللقطة `assets/emulator-wave23-ai-web.png`
بتوري صفحة الذكاء: «المزود جاهز؟ غلط» بصراحة (مفيش مفتاح)،
تقدير رموز 23 وتشابه متجهات 1 مرسومين من دوال الموجة. تبويب
الويب اتفتح واتصور: واجهة المتصفح مرسومة وexample.com فشل
DNS (`ERR_NAME_NOT_RESOLVED`) لأن المحاكي من غير شبكة خارجية —
تحميل صفحة حقيقية ووضع القراءة على محتوى فعلي مش متثبتين
باللقطة دي. العملية فضلت حية ومفيش `FATAL EXCEPTION`.
المحاكي اتقفل بعد الجولة.

## حدود البرهان ده

- المحاكي أندرويد 28 x86_64 بمحاكاة برمجية ورسوميات
  SwiftShader؛ ده مش A72 (أندرويد 14/15، arm64، GPU حقيقي).
  نجاح هنا يعني التطبيق بيتبنى وبيتثبت وبيفتح ويرسم واجهته،
  ومش يعني أداء أو سلاسة على الهاتف.
- ميزات محتاجة عتاد أو حسابات حقيقية (بصمة، GPS حقيقي، شبكة
  خارجية) مش بتتثبت باللقطات دي؛ اللي بيبان هو الشاشة الأولى
  ومسار التنقل اللي اتضغط فعلاً.
- أي تطبيق يفشل تثبيته أو فتحه بيتسجل هنا بسببه بدل ما يتشال
  من الجدول.
