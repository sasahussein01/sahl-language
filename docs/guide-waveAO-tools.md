# دليل أدوات موجة AO — تدقيق قوالب وأمثلة

كل أداة بتفحص القوالب المسجلة كلها، وبتفرق بين كسر
(issues) وملاحظة قالب قديم (notes). التشغيل العادي بيطبع
ملخص، و`--json` تقرير كامل، و`--check` بيخرج بكود 1 لو
فيه كسر — مناسب لبوابات CI وأدوات الوكلاء.


## `service_template_claim_audit`

ادعاءات خدمات AO: حد صريح في README والرئيسية والخدمة والإعدادات، ومنع عبارات الحجز والدفع الفعلي ونداءات الشبكة.

```bash
python3 tools/service_template_claim_audit.py
python3 tools/service_template_claim_audit.py --json
python3 tools/service_template_claim_audit.py --check
```


## `service_example_coverage_audit`

تغطية أمثلة AO: 96 برنامجاً، 6 لكل قالب، استيراد خدمة وطباعتين وتعليق حد صريح.

```bash
python3 tools/service_example_coverage_audit.py
python3 tools/service_example_coverage_audit.py --json
python3 tools/service_example_coverage_audit.py --check
```


## `template_architecture_paths_audit`

مسارات المعمارية: الشجرة الستة وكتلة التطبيق الوحيدة في docs/architecture.md.

```bash
python3 tools/template_architecture_paths_audit.py
python3 tools/template_architecture_paths_audit.py --json
python3 tools/template_architecture_paths_audit.py --check
```


## `template_colors_doc_audit`

وثيقة الألوان: الأساسي والناعم من التوكنز حرفياً وثيم calm-light وقاعدة منع النيون.

```bash
python3 tools/template_colors_doc_audit.py
python3 tools/template_colors_doc_audit.py --json
python3 tools/template_colors_doc_audit.py --check
```


## `template_manifest_hotreload_audit`

المانيفست: اتجاه rtl ولغة sahl ومسار التوكنز وإعادة تحميل ساخنة بعقد موحد.

```bash
python3 tools/template_manifest_hotreload_audit.py
python3 tools/template_manifest_hotreload_audit.py --json
python3 tools/template_manifest_hotreload_audit.py --check
```


## `template_tokens_scale_audit`

مقاييس التوكنز: مسافات وأنصاف أقطار وخطوط وحركة موحدة عبر القوالب الحديثة.

```bash
python3 tools/template_tokens_scale_audit.py
python3 tools/template_tokens_scale_audit.py --json
python3 tools/template_tokens_scale_audit.py --check
```


## `template_nav_page_icon_sync_audit`

مزامنة التنقل: أيقونات الصفحات الثلاث تطابق أيقونات شريط التنقل بنفس الترتيب.

```bash
python3 tools/template_nav_page_icon_sync_audit.py
python3 tools/template_nav_page_icon_sync_audit.py --json
python3 tools/template_nav_page_icon_sync_audit.py --check
```


## `template_settings_handle_audit`

مقابض الإعدادات: مفتاحا إشعارات واهتزاز وعرض حالة ملحقة باسم القالب.

```bash
python3 tools/template_settings_handle_audit.py
python3 tools/template_settings_handle_audit.py --json
python3 tools/template_settings_handle_audit.py --check
```


الأدوات الست العامة (`template_*`) بتشتغل على كل قالب
حديث (رئيسية فيها زر ضيف العنصر وتفاصيل فيها شريحة نص
الهدف) وبتسيب القديم ملاحظة، وأداتا `service_*` مقصورتان
على قوالب موجة AO الستة عشر وبرامجها الـ96. كشف الكسر
الاصطناعي لكل أداة متغطي في `tests/test_waveAO_templates.py`.
