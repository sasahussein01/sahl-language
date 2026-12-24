# دليل أدوات تدقيق موجة AI

ثماني أدوات تدقيق جديدة في موجة AI، كلها بواجهة واحدة:
تقرير نصي أو JSON، و--check بيرجع 1 لو فيه قالب مكسور.

## ادعاءات قوالب AI — `tools/ai_template_claim_audit.py` (موجة AI)

حد صريح «مش نموذج ذكاء اصطناعي حقيقي» في README والرئيسية والخدمة، ومنع عبارات التشغيل الفعلي وأي نداء شبكة أو رابط أو مفتاح في الخدمة. بيفحص كل القوالب المسجلة وبيبلغ أي كسر بالاسم،
والقوالب التاريخية اللي قبل النمط الحديث بتتسجل ملاحظات
مش كسور، عشان --check يفضل نضيف من غير ما يخفي كسر جديد.

```bash
python3 tools/ai_template_claim_audit.py
python3 tools/ai_template_claim_audit.py --json
python3 tools/ai_template_claim_audit.py --check
```

الكشف الاصطناعي للكسر متغطي في
`tests/test_waveAI_templates.py`: نسخة مصطنعة مكسورة في
النقطة دي بالذات لازم تظهر في قائمة المكسورة، والقوالب
الستة عشر الجديدة لازم تعدي من غير كسور.

## تغطية أمثلة AI — `tools/ai_example_coverage_audit.py` (موجة AI)

96 برنامجاً في programs-waveAI، ستة لكل قالب، كل واحد بيستورد خدمة قالبه وبيطبع ناتجين، وبرامج الحسابات بتعليق حد صريح. بيفحص كل القوالب المسجلة وبيبلغ أي كسر بالاسم،
والقوالب التاريخية اللي قبل النمط الحديث بتتسجل ملاحظات
مش كسور، عشان --check يفضل نضيف من غير ما يخفي كسر جديد.

```bash
python3 tools/ai_example_coverage_audit.py
python3 tools/ai_example_coverage_audit.py --json
python3 tools/ai_example_coverage_audit.py --check
```

الكشف الاصطناعي للكسر متغطي في
`tests/test_waveAI_templates.py`: نسخة مصطنعة مكسورة في
النقطة دي بالذات لازم تظهر في قائمة المكسورة، والقوالب
الستة عشر الجديدة لازم تعدي من غير كسور.

## أيقونات قائمة التجهيز — `tools/template_checklist_icon_audit.py` (موجة AI)

ثلاث خطوات تجهيز بأيقونة check_circle وتنبيه بنفس نص الخطوة حرفياً ومن غير تكرار. بيفحص كل القوالب المسجلة وبيبلغ أي كسر بالاسم،
والقوالب التاريخية اللي قبل النمط الحديث بتتسجل ملاحظات
مش كسور، عشان --check يفضل نضيف من غير ما يخفي كسر جديد.

```bash
python3 tools/template_checklist_icon_audit.py
python3 tools/template_checklist_icon_audit.py --json
python3 tools/template_checklist_icon_audit.py --check
```

الكشف الاصطناعي للكسر متغطي في
`tests/test_waveAI_templates.py`: نسخة مصطنعة مكسورة في
النقطة دي بالذات لازم تظهر في قائمة المكسورة، والقوالب
الستة عشر الجديدة لازم تعدي من غير كسور.

## شرائح صفحة التقدم — `tools/template_details_chip_audit.py` (موجة AI)

نص الهدف وschedule، الهدف كامل وstar، قربت وfavorite، بالترتيب، وكلها تحدّث مقبض التقدم. بيفحص كل القوالب المسجلة وبيبلغ أي كسر بالاسم،
والقوالب التاريخية اللي قبل النمط الحديث بتتسجل ملاحظات
مش كسور، عشان --check يفضل نضيف من غير ما يخفي كسر جديد.

```bash
python3 tools/template_details_chip_audit.py
python3 tools/template_details_chip_audit.py --json
python3 tools/template_details_chip_audit.py --check
```

الكشف الاصطناعي للكسر متغطي في
`tests/test_waveAI_templates.py`: نسخة مصطنعة مكسورة في
النقطة دي بالذات لازم تظهر في قائمة المكسورة، والقوالب
الستة عشر الجديدة لازم تعدي من غير كسور.

## زر بطاقة النموذج — `tools/template_card_button_audit.py` (موجة AI)

زر سجّل إنجاز بـcheck_circle، ومفتاح العدّاد يساوي مفتاح تصفير التقدم، ونقاط المتابعة معروضة. بيفحص كل القوالب المسجلة وبيبلغ أي كسر بالاسم،
والقوالب التاريخية اللي قبل النمط الحديث بتتسجل ملاحظات
مش كسور، عشان --check يفضل نضيف من غير ما يخفي كسر جديد.

```bash
python3 tools/template_card_button_audit.py
python3 tools/template_card_button_audit.py --json
python3 tools/template_card_button_audit.py --check
```

الكشف الاصطناعي للكسر متغطي في
`tests/test_waveAI_templates.py`: نسخة مصطنعة مكسورة في
النقطة دي بالذات لازم تظهر في قائمة المكسورة، والقوالب
الستة عشر الجديدة لازم تعدي من غير كسور.

## نصف قطر ومسافة الثيم — `tools/template_theme_radius_audit.py` (موجة AI)

اتفاق التوكنز والثيم على نصف قطر البطاقة ومسافة الصفحة واللون الأساسي. بيفحص كل القوالب المسجلة وبيبلغ أي كسر بالاسم،
والقوالب التاريخية اللي قبل النمط الحديث بتتسجل ملاحظات
مش كسور، عشان --check يفضل نضيف من غير ما يخفي كسر جديد.

```bash
python3 tools/template_theme_radius_audit.py
python3 tools/template_theme_radius_audit.py --json
python3 tools/template_theme_radius_audit.py --check
```

الكشف الاصطناعي للكسر متغطي في
`tests/test_waveAI_templates.py`: نسخة مصطنعة مكسورة في
النقطة دي بالذات لازم تظهر في قائمة المكسورة، والقوالب
الستة عشر الجديدة لازم تعدي من غير كسور.

## شكل دخان القالب — `tools/template_smoke_shape_audit.py` (موجة AI)

استيراد نموذج وتخزين وخدمة مجال، وطباعتين بالضبط إحداهما سطر عرض النموذج. بيفحص كل القوالب المسجلة وبيبلغ أي كسر بالاسم،
والقوالب التاريخية اللي قبل النمط الحديث بتتسجل ملاحظات
مش كسور، عشان --check يفضل نضيف من غير ما يخفي كسر جديد.

```bash
python3 tools/template_smoke_shape_audit.py
python3 tools/template_smoke_shape_audit.py --json
python3 tools/template_smoke_shape_audit.py --check
```

الكشف الاصطناعي للكسر متغطي في
`tests/test_waveAI_templates.py`: نسخة مصطنعة مكسورة في
النقطة دي بالذات لازم تظهر في قائمة المكسورة، والقوالب
الستة عشر الجديدة لازم تعدي من غير كسور.

## تأكيدات اختبار المنطق — `tools/template_test_assert_audit.py` (موجة AI)

استيراد ثيم ونموذج وتخزين وخدمة، و15 تأكيداً على الأقل، وطباعة نجاح باسم القالب. بيفحص كل القوالب المسجلة وبيبلغ أي كسر بالاسم،
والقوالب التاريخية اللي قبل النمط الحديث بتتسجل ملاحظات
مش كسور، عشان --check يفضل نضيف من غير ما يخفي كسر جديد.

```bash
python3 tools/template_test_assert_audit.py
python3 tools/template_test_assert_audit.py --json
python3 tools/template_test_assert_audit.py --check
```

الكشف الاصطناعي للكسر متغطي في
`tests/test_waveAI_templates.py`: نسخة مصطنعة مكسورة في
النقطة دي بالذات لازم تظهر في قائمة المكسورة، والقوالب
الستة عشر الجديدة لازم تعدي من غير كسور.

