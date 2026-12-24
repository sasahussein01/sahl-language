# دليل أدوات موجة AL — تدقيق قوالب وأمثلة

كل أداة بتفحص القوالب المسجلة كلها، وبتفرق بين كسر
(issues) وملاحظة قالب قديم (notes). التشغيل العادي بيطبع
ملخص، و`--json` تقرير كامل، و`--check` بيخرج بكود 1 لو
فيه كسر — مناسب لبوابات CI وأدوات الوكلاء.

## `hobby_template_claim_audit`

ادعاءات قوالب AL: الحد الصريح في README والرئيسية والخدمة، ومنع عبارات اللعب الفعلي ونداءات الشبكة في الخدمة.

```bash
python3 tools/hobby_template_claim_audit.py
python3 tools/hobby_template_claim_audit.py --json
python3 tools/hobby_template_claim_audit.py --check
```

## `hobby_example_coverage_audit`

تغطية أمثلة AL: 96 برنامجاً في programs-waveAL، ستة لكل قالب، استيراد خدمة وطباعتين وتعليق حد صريح في الحسابات.

```bash
python3 tools/hobby_example_coverage_audit.py
python3 tools/hobby_example_coverage_audit.py --json
python3 tools/hobby_example_coverage_audit.py --check
```

## `template_header_card_audit`

بطاقة ترويسة القوالب الحديثة: عنوان nameAr ووصف المانيفست حرفياً وشارة قالب سهل وحركة نجاح.

```bash
python3 tools/template_header_card_audit.py
python3 tools/template_header_card_audit.py --json
python3 tools/template_header_card_audit.py --check
```

## `template_agents_limit_audit`

دليل وكلاء القوالب الحديثة: حدود صريحة وقاعدة سهل بس وأوامر doctor وcheck.

```bash
python3 tools/template_agents_limit_audit.py
python3 tools/template_agents_limit_audit.py --json
python3 tools/template_agents_limit_audit.py --check
```

## `template_docs_limit_audit`

توثيق القوالب الحديثة: وصف المانيفست في docs/README وقسم حدود صريحة وأوامر فحص.

```bash
python3 tools/template_docs_limit_audit.py
python3 tools/template_docs_limit_audit.py --json
python3 tools/template_docs_limit_audit.py --check
```

## `template_home_description_audit`

الشاشة الرئيسية الحديثة: وصف وعنوان المانيفست حرفياً في البطاقة الأولى.

```bash
python3 tools/template_home_description_audit.py
python3 tools/template_home_description_audit.py --json
python3 tools/template_home_description_audit.py --check
```

## `template_service_count_audit`

خدمة المجال الحديثة: ثماني دوال بالضبط (4 حسابات ونقاط وتقدم وعد تنازلي ووصف قرب) واستيراد رياضيات.

```bash
python3 tools/template_service_count_audit.py
python3 tools/template_service_count_audit.py --json
python3 tools/template_service_count_audit.py --check
```

## `template_test_import_audit`

اختبار منطق القوالب الحديثة: استيراد الثيم والنموذج والتخزين وخدمة المجال.

```bash
python3 tools/template_test_import_audit.py
python3 tools/template_test_import_audit.py --json
python3 tools/template_test_import_audit.py --check
```

الأدوات الست العامة (`template_*`) بتشتغل على كل قالب
حديث (رئيسية فيها زر ضيف العنصر وتفاصيل فيها شريحة نص
الهدف) وبتسيب القديم ملاحظة، وأداتا `hobby_*` مقصورتان
على قوالب موجة AL الستة عشر وبرامجها الـ96. كشف الكسر
الاصطناعي لكل أداة متغطي في `tests/test_waveAL_templates.py`.
