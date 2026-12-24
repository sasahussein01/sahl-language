# دليل أدوات موجة AR — تدقيق قوالب وأمثلة

كل أداة بتفحص القوالب المسجلة كلها، وبتفرق بين كسر
(issues) وملاحظة قالب قديم (notes). التشغيل العادي بيطبع
ملخص، و`--json` تقرير كامل، و`--check` بيخرج بكود 1 لو
فيه كسر — مناسب لبوابات CI وأدوات الوكلاء.


## `neighborhood_template_claim_audit`

ادعاءات محلات وورش AR: حد صريح في README والرئيسية والخدمة والإعدادات، ومنع عبارات الحجز والدفع الفعلي ونداءات الشبكة.

```bash
python3 tools/neighborhood_template_claim_audit.py
python3 tools/neighborhood_template_claim_audit.py --json
python3 tools/neighborhood_template_claim_audit.py --check
```


## `neighborhood_example_coverage_audit`

تغطية أمثلة AR: 96 برنامجاً، 6 لكل قالب، استيراد خدمة وطباعتين وتعليق حد صريح.

```bash
python3 tools/neighborhood_example_coverage_audit.py
python3 tools/neighborhood_example_coverage_audit.py --json
python3 tools/neighborhood_example_coverage_audit.py --check
```


## `template_home_countdown_args_audit`

عد تنازلي الرئيسية: نص «متبقي ليوم T والنهاردة D» يطابق وسائط دالة الأيام، والهدف أكبر من النهاردة.

```bash
python3 tools/template_home_countdown_args_audit.py
python3 tools/template_home_countdown_args_audit.py --json
python3 tools/template_home_countdown_args_audit.py --check
```


## `template_home_points_chip_audit`

شريحة نقاط الرئيسية: رقم «نقاط N متابعة» يطابق وسيط دالة النقاط حرفياً.

```bash
python3 tools/template_home_points_chip_audit.py
python3 tools/template_home_points_chip_audit.py --json
python3 tools/template_home_points_chip_audit.py --check
```


## `template_details_last_item_key_audit`

مفتاح آخر عنصر: التفاصيل تقرأ نفس مفتاح «اخر_..._واحدة» اللي الرئيسية بتحفظه.

```bash
python3 tools/template_details_last_item_key_audit.py
python3 tools/template_details_last_item_key_audit.py --json
python3 tools/template_details_last_item_key_audit.py --check
```


## `template_model_near_threshold_audit`

عتبة قرب النموذج: دالة هل_...قربت ترجع حقل الأيام <= 3 بالضبط.

```bash
python3 tools/template_model_near_threshold_audit.py
python3 tools/template_model_near_threshold_audit.py --json
python3 tools/template_model_near_threshold_audit.py --check
```


## `template_card_status_handle_audit`

مقبض حالة البطاقة: تحديث عرض_حالة_<slug> بحارس فاضي وتنبيه واهتزاز بعد التسجيل.

```bash
python3 tools/template_card_status_handle_audit.py
python3 tools/template_card_status_handle_audit.py --json
python3 tools/template_card_status_handle_audit.py --check
```


## `template_variant_storage_key_audit`

مفاتيح variant السقالة: مفاتيح تخزين home المسجل تطابق مفاتيح الرئيسية على القرص.

```bash
python3 tools/template_variant_storage_key_audit.py
python3 tools/template_variant_storage_key_audit.py --json
python3 tools/template_variant_storage_key_audit.py --check
```


الأدوات الست العامة (`template_*`) بتشتغل على كل قالب
حديث (رئيسية فيها زر ضيف العنصر وتفاصيل فيها شريحة نص
الهدف) وبتسيب القديم ملاحظة، وأداتا `neighborhood_*` مقصورتان
على قوالب موجة AR الستة عشر وبرامجها الـ96. كشف الكسر
الاصطناعي لكل أداة متغطي في `tests/test_waveAR_templates.py`.
