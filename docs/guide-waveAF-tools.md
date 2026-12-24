# دليل أدوات تدقيق موجة AF

ثماني أدوات تدقيق جديدة في موجة AF، كلها بواجهة واحدة:
تقرير نصي أو JSON، و--check بيرجع 1 لو فيه قالب مكسور.

## أيقونات التنقل — `tools/template_nav_icon_audit.py` (موجة AF)

كل صفحة يقابلها عنصر تنقل بنفس العنوان والأيقونة والترتيب. بيفحص كل القوالب المسجلة وبيبلغ أي كسر بالاسم،
والقوالب التاريخية اللي قبل النمط الحديث بتتسجل ملاحظات
مش كسور، عشان --check يفضل نضيف من غير ما يخفي كسر جديد.

```bash
python3 tools/template_nav_icon_audit.py
python3 tools/template_nav_icon_audit.py --json
python3 tools/template_nav_icon_audit.py --check
```

الكشف الاصطناعي للكسر متغطي في
`tests/test_waveAF_templates.py`: قالب alpha مصطنع مكسور
في النقطة دي بالذات لازم يظهر في قائمة المكسورة، والقوالب
الستة عشر الجديدة لازم تعدي من غير ملاحظات.

## مقابض الحالة — `tools/template_state_handle_audit.py` (موجة AF)

مقابض عرض الحالة والتقدم معرّفة في الحالة ومسندة في الشاشتين. بيفحص كل القوالب المسجلة وبيبلغ أي كسر بالاسم،
والقوالب التاريخية اللي قبل النمط الحديث بتتسجل ملاحظات
مش كسور، عشان --check يفضل نضيف من غير ما يخفي كسر جديد.

```bash
python3 tools/template_state_handle_audit.py
python3 tools/template_state_handle_audit.py --json
python3 tools/template_state_handle_audit.py --check
```

الكشف الاصطناعي للكسر متغطي في
`tests/test_waveAF_templates.py`: قالب alpha مصطنع مكسور
في النقطة دي بالذات لازم يظهر في قائمة المكسورة، والقوالب
الستة عشر الجديدة لازم تعدي من غير ملاحظات.

## تناظر التخزين — `tools/template_storage_symmetry_audit.py` (موجة AF)

بادئة الحفظ والقراءة واحدة باسم القالب والحفظ يرجع القيمة. بيفحص كل القوالب المسجلة وبيبلغ أي كسر بالاسم،
والقوالب التاريخية اللي قبل النمط الحديث بتتسجل ملاحظات
مش كسور، عشان --check يفضل نضيف من غير ما يخفي كسر جديد.

```bash
python3 tools/template_storage_symmetry_audit.py
python3 tools/template_storage_symmetry_audit.py --json
python3 tools/template_storage_symmetry_audit.py --check
```

الكشف الاصطناعي للكسر متغطي في
`tests/test_waveAF_templates.py`: قالب alpha مصطنع مكسور
في النقطة دي بالذات لازم يظهر في قائمة المكسورة، والقوالب
الستة عشر الجديدة لازم تعدي من غير ملاحظات.

## مزامنة المانيفست — `tools/template_manifest_config_sync_audit.py` (موجة AF)

اتفاق المانيفست وإعدادات النشر والتوكنز على الحزمة والصلاحيات والدخول والاسم واللون وRTL. بيفحص كل القوالب المسجلة وبيبلغ أي كسر بالاسم،
والقوالب التاريخية اللي قبل النمط الحديث بتتسجل ملاحظات
مش كسور، عشان --check يفضل نضيف من غير ما يخفي كسر جديد.

```bash
python3 tools/template_manifest_config_sync_audit.py
python3 tools/template_manifest_config_sync_audit.py --json
python3 tools/template_manifest_config_sync_audit.py --check
```

الكشف الاصطناعي للكسر متغطي في
`tests/test_waveAF_templates.py`: قالب alpha مصطنع مكسور
في النقطة دي بالذات لازم يظهر في قائمة المكسورة، والقوالب
الستة عشر الجديدة لازم تعدي من غير ملاحظات.

## شكل أيقونة SVG — `tools/template_icon_svg_shape_audit.py` (موجة AF)

خلفية مستديرة بلون الأساسي ودائرة وشريط بالناعم وviewBox ثابت. بيفحص كل القوالب المسجلة وبيبلغ أي كسر بالاسم،
والقوالب التاريخية اللي قبل النمط الحديث بتتسجل ملاحظات
مش كسور، عشان --check يفضل نضيف من غير ما يخفي كسر جديد.

```bash
python3 tools/template_icon_svg_shape_audit.py
python3 tools/template_icon_svg_shape_audit.py --json
python3 tools/template_icon_svg_shape_audit.py --check
```

الكشف الاصطناعي للكسر متغطي في
`tests/test_waveAF_templates.py`: قالب alpha مصطنع مكسور
في النقطة دي بالذات لازم يظهر في قائمة المكسورة، والقوالب
الستة عشر الجديدة لازم تعدي من غير ملاحظات.

## أفعال شرائح الرئيسية — `tools/template_home_chip_action_audit.py` (موجة AF)

ثلاث شرائح مميزة وكل واحدة تحدّث مقبض الحالة. بيفحص كل القوالب المسجلة وبيبلغ أي كسر بالاسم،
والقوالب التاريخية اللي قبل النمط الحديث بتتسجل ملاحظات
مش كسور، عشان --check يفضل نضيف من غير ما يخفي كسر جديد.

```bash
python3 tools/template_home_chip_action_audit.py
python3 tools/template_home_chip_action_audit.py --json
python3 tools/template_home_chip_action_audit.py --check
```

الكشف الاصطناعي للكسر متغطي في
`tests/test_waveAF_templates.py`: قالب alpha مصطنع مكسور
في النقطة دي بالذات لازم يظهر في قائمة المكسورة، والقوالب
الستة عشر الجديدة لازم تعدي من غير ملاحظات.

## فروع الإعدادات — `tools/template_settings_branch_audit.py` (موجة AF)

حفظ الإشعارات والاهتزاز بقيمتي 1 و0 وقراءة المفتاحين. بيفحص كل القوالب المسجلة وبيبلغ أي كسر بالاسم،
والقوالب التاريخية اللي قبل النمط الحديث بتتسجل ملاحظات
مش كسور، عشان --check يفضل نضيف من غير ما يخفي كسر جديد.

```bash
python3 tools/template_settings_branch_audit.py
python3 tools/template_settings_branch_audit.py --json
python3 tools/template_settings_branch_audit.py --check
```

الكشف الاصطناعي للكسر متغطي في
`tests/test_waveAF_templates.py`: قالب alpha مصطنع مكسور
في النقطة دي بالذات لازم يظهر في قائمة المكسورة، والقوالب
الستة عشر الجديدة لازم تعدي من غير ملاحظات.

## استيرادات نقطة الدخول — `tools/template_main_import_audit.py` (موجة AF)

ترتيب الاستيرادات العشرة ووجود كل مستورد على القرص من غير تكرار. بيفحص كل القوالب المسجلة وبيبلغ أي كسر بالاسم،
والقوالب التاريخية اللي قبل النمط الحديث بتتسجل ملاحظات
مش كسور، عشان --check يفضل نضيف من غير ما يخفي كسر جديد.

```bash
python3 tools/template_main_import_audit.py
python3 tools/template_main_import_audit.py --json
python3 tools/template_main_import_audit.py --check
```

الكشف الاصطناعي للكسر متغطي في
`tests/test_waveAF_templates.py`: قالب alpha مصطنع مكسور
في النقطة دي بالذات لازم يظهر في قائمة المكسورة، والقوالب
الستة عشر الجديدة لازم تعدي من غير ملاحظات.
