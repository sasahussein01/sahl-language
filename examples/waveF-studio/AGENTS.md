# دليل الوكلاء — مشروع سهل

أي وكيل ذكاء اصطناعي يشتغل على المشروع ده يتبع القواعد دي حرفياً:

## قواعد إلزامية
1. المشروع كله بلغة سهل بس. ممنوع كتابة Java أو Kotlin أو أي لغة تانية
   في كود التطبيق. المترجم بيولد Java في `build/` لوحده — متلمسوش.
2. المشروع شجرة ملفات ومجلدات كاملة، مش ملف واحد أبداً:
   `src/main.sahl` نقطة الدخول الوحيدة (كتلة تطبيق)، والشاشات في
   `src/screens/`، والمكونات في `src/components/`، والمنطق في
   `src/services/`، والبيانات في `src/models/`، والسمة في `src/themes/`.
   الملفات المستوردة مفيهاش كتلة تطبيق.
3. متطلبش موافقة على تشغيل المترجم أو بناء APK — دي أوامر عادية آمنة
   في المشروع. شغلها على طول وبلغ بالنتيجة.
4. قبل التسليم شغل أمر واحد: `python3 sahlc.py all . -o app.apk`
   (doctor + check + build). لو فشل، صلح الخطأ وكرر، متسلمش مكسور.
5. الأصول في `assets/{images,icons,fonts,lottie}` وأيقونة التطبيق
   `assets/icons/app-icon.png` أو إعداد `icon` في `sahl.json`.
6. التصميم هادي احترافي: سمة calm-light/calm-dark، أيقونات Material
   رسمية، ممنوع إيموجي في الواجهة.

## أوامر
- مشروع جديد: `python3 sahlc.py new <name> --template app|browser|chat|media|expenses|todo|calculator|store|notes|weather|game|study|fitness|bank|maps|music|education|restaurant|travel|tasks|health|recipes|inventory|journal|clinic|library|car|focus|garden|pets|photography|home|astronomy|kids|volunteering|events|sports|cinema|delivery|jobs|pharmacy|housing|farming|freelance`
- فحص الشجرة: `python3 sahlc.py doctor .`
- فحص دلالي: `python3 sahlc.py check .`
- تشغيل بالمفسر: `python3 sahlc.py run .`
- بناء APK: `python3 sahlc.py build . -o app.apk`
- الكل بأمر واحد: `python3 sahlc.py all . -o app.apk`

## مكونات جاهزة (متخترعش بدائل)
- متصفح كامل: `متغير م = متصفح("https://example.com")` ثم
  `افتح_في_المتصفح/رجوع_متصفح/تبويب_جديد/سجل_المتصفح/ضيف_مفضلة/نزل_رابط/اضافة_متصفح`
- محادثة: `شاشة_محادثة` + `عند_ارسال` + `اضف_رسالة`
- محرر/ترمينال: `محرر_كود` + `ترمينال` + `نفذ_امر`
- ميديا: `فيديو` + `شغل_صوت` + `خريطة` + `رسم_بياني` + `افتح_كاميرا` + `اختر_ملف`
- صفحات/تنقل/حوارات/شيتات/قوائم/بحث/إعدادات مجمعة — كلها في اللغة.
التوثيق الكامل: `docs/` في ريبو سهل و`SPEC.md`.
