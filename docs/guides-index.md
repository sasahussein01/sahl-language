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
