# دليل أدوات موجة AU — تدقيق قوالب وأمثلة

كل أداة بتفحص القوالب المسجلة كلها، وبتفرق بين كسر
(issues) وملاحظة قالب قديم (notes). التشغيل العادي بيطبع
ملخص، و`--json` تقرير كامل، و`--check` بيخرج بكود 1 لو
فيه كسر — مناسب لبوابات CI وأدوات الوكلاء.


## `specialist_template_claim_audit`

ادعاءات ورش وترفيه AU: حد صريح في README والرئيسية والخدمة والإعدادات، ومنع عبارات التنفيذ والحجز والدفع الفعلي ونداءات الشبكة.

```bash
python3 tools/specialist_template_claim_audit.py
python3 tools/specialist_template_claim_audit.py --json
python3 tools/specialist_template_claim_audit.py --check
```


## `specialist_example_coverage_audit`

تغطية أمثلة AU: 96 برنامجاً، 6 لكل قالب، استيراد خدمة وطباعتين وتعليق حد صريح.

```bash
python3 tools/specialist_example_coverage_audit.py
python3 tools/specialist_example_coverage_audit.py --json
python3 tools/specialist_example_coverage_audit.py --check
```


## `template_home_calc_chip_args_audit`

وسائط شريحة حساب الرئيسية: أول دالة خدمة بنفس وسائط أول تأكيد في اختبار المنطق.

```bash
python3 tools/template_home_calc_chip_args_audit.py
python3 tools/template_home_calc_chip_args_audit.py --json
python3 tools/template_home_calc_chip_args_audit.py --check
```


## `template_details_near_chip_audit`

شريحة قربت في التفاصيل: دالة وصف قرب موجودة في الخدمة وبوسيط أيام 0..3.

```bash
python3 tools/template_details_near_chip_audit.py
python3 tools/template_details_near_chip_audit.py --json
python3 tools/template_details_near_chip_audit.py --check
```


## `template_card_counter_key_audit`

مفتاح عدّاد البطاقة: البطاقة وشريط التقدم وزر التصفير على مفتاح تخزين واحد.

```bash
python3 tools/template_card_counter_key_audit.py
python3 tools/template_card_counter_key_audit.py --json
python3 tools/template_card_counter_key_audit.py --check
```


## `template_model_display_line_audit`

سطر عرض النموذج: اسم وأيام ومنجزة وحالة قرب في سطر_العرض.

```bash
python3 tools/template_model_display_line_audit.py
python3 tools/template_model_display_line_audit.py --json
python3 tools/template_model_display_line_audit.py --check
```


## `template_home_add_guard_audit`

حارس زر الإضافة: حقل فاضي بتنبيه قبل الزيادة، وحفظ عدد وآخر عنصر، واهتزاز.

```bash
python3 tools/template_home_add_guard_audit.py
python3 tools/template_home_add_guard_audit.py --json
python3 tools/template_home_add_guard_audit.py --check
```


## `template_service_near_bands_audit`

نطاقات وصف القرب: <= 0 ثم <= 3 ثم <= 14 بترتيب تصاعدي وأربع نتائج.

```bash
python3 tools/template_service_near_bands_audit.py
python3 tools/template_service_near_bands_audit.py --json
python3 tools/template_service_near_bands_audit.py --check
```

الأدوات الست العامة (`template_*`) بتشتغل على كل قالب
حديث (رئيسية فيها زر ضيف العنصر وتفاصيل فيها شريحة نص
الهدف) وبتسيب القديم أو غايب النمط ملاحظة، وأداتا
`specialist_*` مقصورتان على قوالب موجة AU الستة عشر
وبرامجها الـ96. كشف الكسر الاصطناعي لكل أداة متغطي في
`tests/test_waveAU_templates.py`.
