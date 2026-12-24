# دليل الوكلاء — wave17-huge

1. المشروع كله سهل بس؛ ممنوع Java/Kotlin يدوياً (المترجم بيولدها في
   `build/`). الملفات المستوردة مفيهاش كتلة تطبيق.
2. شجرة كاملة: كل ميزة في `src/features/<slug>/`
   (screen/component/service/model) واختبارها في `tests/test_<slug>.sahl`
   وبياناتها في `assets/data/<slug>.json`.
3. قبل التسليم: `python3 sahlc.py agent pipeline . -o app.apk --json`
   (verify + build + test). للقطة حقيقية من جوه التطبيق:
   `python3 sahlc.py agent pipeline . -o app.apk --screenshot build/screen.png --json`
   — محتاجة adb ومحاكي/جهاز؛ لو فشلت قول السبب زي ما هو، متخترعش صورة.
4. التصميم هادي: سمة calm-light، أيقونات Material رسمية، ممنوع إيموجي،
   الشريط السفلي 5 عناصر بالكتير وباقي الصفحات من قائمة الرئيسية.
5. التبعيات المقترحة في `docs/features.md` مش مضافة؛ ضيفها بس بطلب
   صريح (`--deps`) واذكر حجمها قبل ما تكبّر الـAPK.
6. صفحات الدفع/الدخول/الذكاء واجهات بداية؛ الربط الحقيقي على الوكيل
   ومفتاح أي API من تخزين آمن أو بيئة بس، ممنوع في الكود.
