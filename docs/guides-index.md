# فهرس أدلة سهل (موجة 36)

الأدلة دي منظمة حسب المجال، وكل دليل بيقول: إمتى تستخدمه، النمط
الصح، مثال شغال، والحدود الصريحة. هي مش بديل عن مرجع الموجات
التفصيلي، لكنها نقطة الدخول العملية لأي مطور أو وكيل.

## الأدلة

| الدليل | المجال | ابدأ بيه لو |
|---|---|---|
| [دليل اللغة](guide-language.md) | نحو ودلالات سهل | بتكتب كود سهل لأول مرة |
| [دليل الواجهة](guide-ui.md) | صفحات ومكونات وتصميم | بتبني شاشات تطبيق |
| [دليل أندرويد](guide-android.md) | صلاحيات وخدمات نظام | محتاج كاميرا/موقع/إشعارات |
| [دليل البيانات](guide-data.md) | تخزين وقواعد وملفات | بيانات لازم تعيش بعد القفل |
| [دليل الشبكة](guide-network.md) | HTTP ومقابس ومتصفح | بتكلم API أو موقع |
| [دليل الألعاب](guide-games.md) | لوحة ومشهد وفيزياء | بتعمل لعبة 2D |
| [دليل الذكاء](guide-ai.md) | محادثة وأدوات وتضمين | بتربط نموذج ذكاء |
| [دليل الأمان](guide-security.md) | أسرار وتشفير وتوقيع | قبل أي نشر |
| [دليل النشر](guide-publishing.md) | release وAAB ومتجر | بتجهز نسخة للمستخدمين |
| [دليل عمل الوكلاء](guide-agent-workflow.md) | سير عمل وكيل ذكاء | وكيل بيبني مشروع كامل |
| [كتاب الوصفات](guide-cookbook.md) | وصفات قصيرة جاهزة | عايز نمط سريع تنسخه |
| [القوالب الجديدة](guide-new-templates.md) | صحة/وصفات/مخزون/يوميات وكتالوج قوالب | بتبدأ تطبيق من قالب |
| [أدوات الوكلاء](guide-agent-tools.md) | موجز مشروع وكتالوج وبحث أمثلة وتشغيل كتل أدلة | وكيل بيشتغل على مشروع قائم |
| [أمثلة مجموعة 11](guide-examples-programs11.md) | 30 برنامجاً بدوال وحساب | عايز مثال شغال تبدأ منه |
| [بناء تطبيق صحة](guide-health-app.md) | قالب health ومنطق مؤشر كتلة وماء ونبض | بتبني تطبيق عادات صحية |
| [وصفات ومخزون ويوميات](guide-recipes-inventory-journal.md) | تحجيم مقادير وتنبيه نفاد ومزاج واستمرارية | بتوسع قالباً من الثلاثة |
| [عيادة ومكتبة وعربية وتركيز](guide-clinic-library-car-focus.md) | قوالب موجة 38 الأربعة ومنطقها | بتبدأ تطبيق مواعيد/كتب/عربية/تركيز |
| [أدوات وكلاء موجة 38](guide-agent-tools-wave38.md) | فحص إنشاء قوالب وكتالوج أمثلة ولقطة نواتج | وكيل بيضيف قالب أو مثال أو بيعدل اللغة |
| [أمثلة مجموعة 12](guide-examples-programs12.md) | 30 برنامجاً: قوائم وخوارزميات وحسابات يومية | عايز مثال شغال تبدأ منه |
| [مجالات موجة H](guide-waveH-domains.md) | تبرعات/مخبز/ورشة/متحف/فرح/مغسلة وبرامجها | بتبدأ تطبيق من قالب جديد |
| [مجالات موجة L](guide-waveL-domains.md) | خياطة/ورد/نحل/تخييم/طباعة/نظارات/قرطاسية/بيطري وبرامجها | بتبدأ تطبيق من قالب جديد |
| [أدوات موجة L](guide-waveL-tools.md) | لوحات ألوان/مفاتيح تخزين/صلاحيات/تعقيد أمثلة/تغطية وثائق | وكيل بيدقق قوالب أو أمثلة أو وثائق |
| [خدمات منزلية موجة Q](guide-waveQ-home-services.md) | سباكة/نجارة/كهرباء/دهانات/نقل/تكييف/أجهزة/شمسية وبرامجها | بتبدأ تطبيق من قالب جديد |
| [أدوات موجة Q](guide-waveQ-tools.md) | تدفق شاشات/تغطية اختبارات قوالب/أصول/تسمية أمثلة/نقاء خدمات | وكيل بيدقق قوالب أو أمثلة |
| [حرف ومهن موجة T](guide-waveT-crafts.md) | حلاقة/صيد/عطور/مجوهرات/خزف/خط/أقفال/رماية/حدادة/تطريز وبرامجها | بتبدأ تطبيق من قالب جديد |
| [أدوات موجة T](guide-waveT-tools.md) | اتساق variant/حدود صريحة/أيقونة وتدرج/استيرادات أمثلة/قوائم تجهيز | وكيل بيدقق قوالب أو أمثلة |

## أدوات مساعدة (موجة 36)

- `tools/project_audit.py` — تدقيق مشروع: بنية، أسرار مكشوفة،
  Java يدوي، TODO، ملفات كبيرة. شغله قبل البناء والنشر.
- `tools/stats_counter.py` — عدّاد أسطر/ملفات صادق بيستبعد
  `.toolchain` و`build` و`dist` والكود المولّد والثنائيات.
- `tools/example_runner.py` — يشغل برامج الأمثلة بالمفسر ويبلغ
  عن أي فشل باسمه، من غير إخفاء.
- `tools/docs_audit.py` — تدقيق التوثيق ضد الكود: روابط ومسارات
  وأوامر CLI وقوالب.
- `tools/agent_brief.py` — موجز مشروع قراءة فقط قبل التعديل:
  صفحات وشاشات وخدمات وتحذيرات وأوامر مقترحة.
- `tools/template_catalog.py` — كتالوج قوالب صادق: مسجل وعلى
  القرص وشجرة كاملة وvariant بس، وإيه الناقص بالاسم.
- `tools/example_search.py` — بحث في برامج الأمثلة بكلمات
  عربي أو إنجليزي مع أمر تشغيل جاهز.
- `tools/guide_code_runner.py` — تشغيل كتل كود سهل في أي دليل
  بالمفسر والإبلاغ عن الفشل برقم الكتلة.
- `tools/template_scaffold_check.py` — إنشاء مشروع مؤقت من كل
  قالب وفحصه (doctor + دلالة + دخان) والإبلاغ بالاسم.
- `tools/example_catalog.py` — كتالوج مجموعات أمثلة البرامج:
  عدّ وعناوين ومشاكل شكلية بالاسم.
- `tools/program_output_snapshot.py` — لقطة نواتج برامج مجموعة
  وكشف انحرافها بعد تعديل اللغة.

```bash
python3 tools/project_audit.py examples/wave24-showcase
python3 tools/stats_counter.py --json
python3 tools/example_runner.py --limit 5
python3 tools/docs_audit.py --quick
python3 tools/agent_brief.py templates/health
python3 tools/template_catalog.py --check
python3 tools/example_search.py مؤشر كتلة
python3 tools/guide_code_runner.py docs/guide-health-app.md
python3 tools/template_scaffold_check.py --only clinic,library,car,focus
python3 tools/example_catalog.py --only programs12
python3 tools/program_output_snapshot.py --only programs12
```

## قواعد ثابتة في كل الأدلة

1. كود التطبيق سهل بس؛ Java المولّد في `build/` مش بيتلّمس.
2. المشروع شجرة كاملة، مش ملف واحد. ابدأ من قالب:
   `python3 sahlc.py new myapp --template app`
3. قبل التسليم: `python3 sahlc.py all myapp -o app.apk`
4. قول صراحة إيه اللي اتجرب: مفسر، بناء، محاكي، ولا جهاز حقيقي.
   برهان محاكي مش برهان هاتف.
5. مفتاح أي API من تخزين آمن أو بيئة بس، ممنوع في الكود.
6. التصميم هادي منسق، أيقونات رسمية، ممنوع إيموجي في الواجهة.

## حدود عامة صريحة

سهل أندرويد بس (مفيش iOS ولا ويب). المفسر للمعاينة والتعلم
وأبطأ من APK المترجم. مفيش VPN بنفق حقيقي، ولا gRPC، ولا بوابة
دفع مدمجة، ولا سجل مكتبات مركزي. التفاصيل في `docs/coverage.md`
و`docs/roadmap.md`، والمواصفة الكاملة في `docs/language-guide.md`
وملف المواصفة في جذر المشروع.

## وثائق موجات مرتبطة من الفهرس

- [coverage-matrix-wave39.md](coverage-matrix-wave39.md)
- [guide-waveF-data-network-ai.md](guide-waveF-data-network-ai.md)
- [lang-wave42.md](lang-wave42.md)
- [review-perf-security-wave-d.md](review-perf-security-wave-d.md)
- [stdlib-wave41.md](stdlib-wave41.md)
- [stdlib-wave42.md](stdlib-wave42.md)
- [stdlib-waveG.md](stdlib-waveG.md)
- [stdlib-waveI.md](stdlib-waveI.md)
- [wave-e-games-media-ai-web.md](wave-e-games-media-ai-web.md)
- [wave-g-health-money-study-travel.md](wave-g-health-money-study-travel.md)
- [wave-j-android.md](wave-j-android.md)
- [wave41-android.md](wave41-android.md)
- [wave41-templates.md](wave41-templates.md)
- [wave42-android.md](wave42-android.md)
- [wave42-templates.md](wave42-templates.md)
- [waveH-templates.md](waveH-templates.md)
- [waveL-templates.md](waveL-templates.md)
- [stdlib-waveK.md](stdlib-waveK.md)
- [guide-waveK-domains.md](guide-waveK-domains.md)
- [guide-waveO-domains.md](guide-waveO-domains.md)
- [stdlib-waveO.md](stdlib-waveO.md)
- [wave-m-review-compiler.md](wave-m-review-compiler.md)
- [wave43-android.md](wave43-android.md)
- [waveQ-templates.md](waveQ-templates.md)
- [waveT-templates.md](waveT-templates.md)
- [waveW-templates.md](waveW-templates.md)
- [guide-waveW-crafts.md](guide-waveW-crafts.md)
- [guide-waveW-tools.md](guide-waveW-tools.md)
- [waveZ-templates.md](waveZ-templates.md)
- [guide-waveZ-crafts.md](guide-waveZ-crafts.md)
- [guide-waveZ-tools.md](guide-waveZ-tools.md)
- [waveAC-templates.md](waveAC-templates.md)
- [guide-waveAC-crafts.md](guide-waveAC-crafts.md)
- [guide-waveAC-tools.md](guide-waveAC-tools.md)
- [wave-ab-android.md](wave-ab-android.md)
- [guide-wave-ab-android.md](guide-wave-ab-android.md)
- [waveAF-templates.md](waveAF-templates.md)
- [guide-waveAF-crafts.md](guide-waveAF-crafts.md)
- [guide-waveAF-tools.md](guide-waveAF-tools.md)
- [waveAI-templates.md](waveAI-templates.md)
- [guide-waveAI-ai.md](guide-waveAI-ai.md)
- [guide-waveAI-tools.md](guide-waveAI-tools.md)
- [wave-ah-android.md](wave-ah-android.md)
- [guide-wave-ah-android.md](guide-wave-ah-android.md)
- [wave-ak-android.md](wave-ak-android.md)
- [guide-wave-ak-android.md](guide-wave-ak-android.md)
- [waveAL-templates.md](waveAL-templates.md)
- [guide-waveAL-hobbies.md](guide-waveAL-hobbies.md)
- [guide-waveAL-tools.md](guide-waveAL-tools.md)
- [stdlib-waveAJ.md](stdlib-waveAJ.md)
- [guide-waveAJ-domains.md](guide-waveAJ-domains.md)
- [waveAO-templates.md](waveAO-templates.md)
- [guide-waveAO-services.md](guide-waveAO-services.md)
- [guide-waveAO-tools.md](guide-waveAO-tools.md)
- [waveAR-templates.md](waveAR-templates.md)
- [guide-waveAR-neighborhood.md](guide-waveAR-neighborhood.md)
- [guide-waveAR-tools.md](guide-waveAR-tools.md)
- [waveAU-templates.md](waveAU-templates.md)
- [guide-waveAU-specialist.md](guide-waveAU-specialist.md)
- [guide-waveAU-tools.md](guide-waveAU-tools.md)
- [waveAX-templates.md](waveAX-templates.md)
- [guide-waveAX-facilities.md](guide-waveAX-facilities.md)
- [guide-waveAX-tools.md](guide-waveAX-tools.md)
- [wave-ba-templates.md](wave-ba-templates.md)
- [guide-wave-ba-community.md](guide-wave-ba-community.md)
- [guide-wave-ba-tools.md](guide-wave-ba-tools.md)
