# دليل أدوات موجة BA — ثماني أدوات تدقيق جديدة

ثماني أدوات تدقيق جديدة مع موجة BA: أداتان خاصتان بالموجة
(ادعاءات وتغطية أمثلة المرافق المجتمعية) وست أدوات عامة
للقوالب الحديثة كلها (تهيئة حالة الرئيسية، حقول إصدار
config، ترتيب أيقونات الشرائح، تنبيهات زر الإضافة، تناظر
عينة الدخان، تأكيد لون ثيم الاختبارات). كل أداة بتشتغل
على الريبو كله من غير شبكة ولا أسرار وبتطلع تقرير JSON
اختياري وبوابة `--check` لخطوط CI.


## `tools/community_template_claim_audit.py`

ادعاءات مرافق مجتمعية BA: حد صريح في README والرئيسية والخدمة والإعدادات، ومنع عبارات التنفيذ والحجز والدفع الفعلي ونداءات الشبكة.

```bash
python3 tools/community_template_claim_audit.py            # تقرير مختصر
python3 tools/community_template_claim_audit.py --json     # تقرير JSON كامل لكل قالب
python3 tools/community_template_claim_audit.py --check    # خروج 1 لو فيه قالب مكسور
```

التقرير فيه `registered` (240 قالباً مسجلاً) و`consistent`
و`broken` (أسماء المكسورة) و`modern` (كام قالب خاضع
للتدقيق فعلاً) وصف لكل قالب فيه `issues` و`notes`.
القالب القديم أو اللي بره نطاق الأداة ملاحظة مش كسر،
عشان الأدوات الجديدة ما تكسرش تاريخ الريبو؛ الكسر بيتحسب
بس على القوالب الخاضعة للصيغة الحديثة أو قوالب موجة BA.


## `tools/community_example_coverage_audit.py`

تغطية أمثلة BA: 96 برنامجاً، 6 لكل قالب، استيراد خدمة وطباعتين وتعليق حد صريح.

```bash
python3 tools/community_example_coverage_audit.py            # تقرير مختصر
python3 tools/community_example_coverage_audit.py --json     # تقرير JSON كامل لكل قالب
python3 tools/community_example_coverage_audit.py --check    # خروج 1 لو فيه قالب مكسور
```

التقرير فيه `registered` (240 قالباً مسجلاً) و`consistent`
و`broken` (أسماء المكسورة) و`modern` (كام قالب خاضع
للتدقيق فعلاً) وصف لكل قالب فيه `issues` و`notes`.
القالب القديم أو اللي بره نطاق الأداة ملاحظة مش كسر،
عشان الأدوات الجديدة ما تكسرش تاريخ الريبو؛ الكسر بيتحسب
بس على القوالب الخاضعة للصيغة الحديثة أو قوالب موجة BA.


## `tools/template_home_status_init_audit.py`

تهيئة حالة الرئيسية: مقبض عرض_حالة_<slug> يبدأ بـ«عددك: » وبيعرض آخر عنصر محفوظ.

```bash
python3 tools/template_home_status_init_audit.py            # تقرير مختصر
python3 tools/template_home_status_init_audit.py --json     # تقرير JSON كامل لكل قالب
python3 tools/template_home_status_init_audit.py --check    # خروج 1 لو فيه قالب مكسور
```

التقرير فيه `registered` (240 قالباً مسجلاً) و`consistent`
و`broken` (أسماء المكسورة) و`modern` (كام قالب خاضع
للتدقيق فعلاً) وصف لكل قالب فيه `issues` و`notes`.
القالب القديم أو اللي بره نطاق الأداة ملاحظة مش كسر،
عشان الأدوات الجديدة ما تكسرش تاريخ الريبو؛ الكسر بيتحسب
بس على القوالب الخاضعة للصيغة الحديثة أو قوالب موجة BA.


## `tools/template_config_release_audit.py`

حقول إصدار config: orientation=portrait وrtl=true وversionCode=1 وversionName يطابق version المانيفست.

```bash
python3 tools/template_config_release_audit.py            # تقرير مختصر
python3 tools/template_config_release_audit.py --json     # تقرير JSON كامل لكل قالب
python3 tools/template_config_release_audit.py --check    # خروج 1 لو فيه قالب مكسور
```

التقرير فيه `registered` (240 قالباً مسجلاً) و`consistent`
و`broken` (أسماء المكسورة) و`modern` (كام قالب خاضع
للتدقيق فعلاً) وصف لكل قالب فيه `issues` و`notes`.
القالب القديم أو اللي بره نطاق الأداة ملاحظة مش كسر،
عشان الأدوات الجديدة ما تكسرش تاريخ الريبو؛ الكسر بيتحسب
بس على القوالب الخاضعة للصيغة الحديثة أو قوالب موجة BA.


## `tools/template_chip_icon_order_audit.py`

ترتيب أيقونات الشرائح: الرئيسية star/schedule/favorite والتقدم schedule/star/favorite.

```bash
python3 tools/template_chip_icon_order_audit.py            # تقرير مختصر
python3 tools/template_chip_icon_order_audit.py --json     # تقرير JSON كامل لكل قالب
python3 tools/template_chip_icon_order_audit.py --check    # خروج 1 لو فيه قالب مكسور
```

التقرير فيه `registered` (240 قالباً مسجلاً) و`consistent`
و`broken` (أسماء المكسورة) و`modern` (كام قالب خاضع
للتدقيق فعلاً) وصف لكل قالب فيه `issues` و`notes`.
القالب القديم أو اللي بره نطاق الأداة ملاحظة مش كسر،
عشان الأدوات الجديدة ما تكسرش تاريخ الريبو؛ الكسر بيتحسب
بس على القوالب الخاضعة للصيغة الحديثة أو قوالب موجة BA.


## `tools/template_home_add_toast_audit.py`

تنبيهات زر الإضافة: «اكتب الاسم الأول» و«اتضاف بنجاح» واهتز(30).

```bash
python3 tools/template_home_add_toast_audit.py            # تقرير مختصر
python3 tools/template_home_add_toast_audit.py --json     # تقرير JSON كامل لكل قالب
python3 tools/template_home_add_toast_audit.py --check    # خروج 1 لو فيه قالب مكسور
```

التقرير فيه `registered` (240 قالباً مسجلاً) و`consistent`
و`broken` (أسماء المكسورة) و`modern` (كام قالب خاضع
للتدقيق فعلاً) وصف لكل قالب فيه `issues` و`notes`.
القالب القديم أو اللي بره نطاق الأداة ملاحظة مش كسر،
عشان الأدوات الجديدة ما تكسرش تاريخ الريبو؛ الكسر بيتحسب
بس على القوالب الخاضعة للصيغة الحديثة أو قوالب موجة BA.


## `tools/template_smoke_sample_sync_audit.py`

تناظر عينة الدخان: أول عينة بطاقة رئيسية موجودة في الدخان واختبار المنطق بنفس الاسم.

```bash
python3 tools/template_smoke_sample_sync_audit.py            # تقرير مختصر
python3 tools/template_smoke_sample_sync_audit.py --json     # تقرير JSON كامل لكل قالب
python3 tools/template_smoke_sample_sync_audit.py --check    # خروج 1 لو فيه قالب مكسور
```

التقرير فيه `registered` (240 قالباً مسجلاً) و`consistent`
و`broken` (أسماء المكسورة) و`modern` (كام قالب خاضع
للتدقيق فعلاً) وصف لكل قالب فيه `issues` و`notes`.
القالب القديم أو اللي بره نطاق الأداة ملاحظة مش كسر،
عشان الأدوات الجديدة ما تكسرش تاريخ الريبو؛ الكسر بيتحسب
بس على القوالب الخاضعة للصيغة الحديثة أو قوالب موجة BA.


## `tools/template_test_theme_assert_audit.py`

تأكيد لون الثيم: اختبار المنطق يؤكد لون_الأساسي يساوي accent التوكنز حرفياً.

```bash
python3 tools/template_test_theme_assert_audit.py            # تقرير مختصر
python3 tools/template_test_theme_assert_audit.py --json     # تقرير JSON كامل لكل قالب
python3 tools/template_test_theme_assert_audit.py --check    # خروج 1 لو فيه قالب مكسور
```

التقرير فيه `registered` (240 قالباً مسجلاً) و`consistent`
و`broken` (أسماء المكسورة) و`modern` (كام قالب خاضع
للتدقيق فعلاً) وصف لكل قالب فيه `issues` و`notes`.
القالب القديم أو اللي بره نطاق الأداة ملاحظة مش كسر،
عشان الأدوات الجديدة ما تكسرش تاريخ الريبو؛ الكسر بيتحسب
بس على القوالب الخاضعة للصيغة الحديثة أو قوالب موجة BA.
