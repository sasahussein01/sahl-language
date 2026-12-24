# دليل أدوات موجة AX — ثماني أدوات تدقيق جديدة

ثماني أدوات تدقيق جديدة مع موجة AX: أداتان خاصتان بالموجة
(ادعاءات وتغطية أمثلة المرافق والمهن) وست أدوات عامة
للقوالب الحديثة كلها (تناظر تنبيه القائمة، تأكيدات
النقاط، تناظر حد الـvariant، حد زر عن التطبيق، وسائط
حساب الدخان، تناظر مفاتيح عدّاد الرئيسية). كل أداة
بتشتغل على الريبو كله من غير شبكة وبتطلع تقرير JSON
اختياري وبوابة `--check` لخطوط CI.

## `tools/facility_template_claim_audit.py`

ادعاءات مرافق ومهن AX: حد صريح في README والرئيسية والخدمة والإعدادات، ومنع عبارات التنفيذ والحجز والدفع الفعلي ونداءات الشبكة.

```bash
python3 tools/facility_template_claim_audit.py            # تقرير مختصر
python3 tools/facility_template_claim_audit.py --json     # تقرير JSON كامل لكل قالب
python3 tools/facility_template_claim_audit.py --check    # خروج 1 لو فيه قالب مكسور
```

التقرير فيه `registered` (224 قالباً مسجلاً) و`consistent`
و`broken` (أسماء المكسورة) و`modern` (كام قالب خاضع
للتدقيق فعلاً) وصف لكل قالب فيه `issues` و`notes`.
القالب القديم أو اللي بره نطاق الأداة ملاحظة مش كسر،
عشان الأدوات الجديدة ما تكسرش تاريخ الريبو؛ الكسر بيتحسب
بس على القوالب الخاضعة للصيغة الحديثة أو قوالب موجة AX.

## `tools/facility_example_coverage_audit.py`

تغطية أمثلة AX: 96 برنامجاً، 6 لكل قالب، استيراد خدمة وطباعتين وتعليق حد صريح.

```bash
python3 tools/facility_example_coverage_audit.py            # تقرير مختصر
python3 tools/facility_example_coverage_audit.py --json     # تقرير JSON كامل لكل قالب
python3 tools/facility_example_coverage_audit.py --check    # خروج 1 لو فيه قالب مكسور
```

التقرير فيه `registered` (224 قالباً مسجلاً) و`consistent`
و`broken` (أسماء المكسورة) و`modern` (كام قالب خاضع
للتدقيق فعلاً) وصف لكل قالب فيه `issues` و`notes`.
القالب القديم أو اللي بره نطاق الأداة ملاحظة مش كسر،
عشان الأدوات الجديدة ما تكسرش تاريخ الريبو؛ الكسر بيتحسب
بس على القوالب الخاضعة للصيغة الحديثة أو قوالب موجة AX.

## `tools/template_checklist_toast_sync_audit.py`

تناظر تنبيه قائمة التجهيز: تنبيه كل عنصر_قائمة يطابق نصه حرفياً وعددها ثلاثة.

```bash
python3 tools/template_checklist_toast_sync_audit.py            # تقرير مختصر
python3 tools/template_checklist_toast_sync_audit.py --json     # تقرير JSON كامل لكل قالب
python3 tools/template_checklist_toast_sync_audit.py --check    # خروج 1 لو فيه قالب مكسور
```

التقرير فيه `registered` (224 قالباً مسجلاً) و`consistent`
و`broken` (أسماء المكسورة) و`modern` (كام قالب خاضع
للتدقيق فعلاً) وصف لكل قالب فيه `issues` و`notes`.
القالب القديم أو اللي بره نطاق الأداة ملاحظة مش كسر،
عشان الأدوات الجديدة ما تكسرش تاريخ الريبو؛ الكسر بيتحسب
بس على القوالب الخاضعة للصيغة الحديثة أو قوالب موجة AX.

## `tools/template_service_points_assert_audit.py`

تأكيدات نقاط الخدمة: اختبار المنطق يؤكد منحنى النقاط عند 0 و10، وعند 20 لو أكدها.

```bash
python3 tools/template_service_points_assert_audit.py            # تقرير مختصر
python3 tools/template_service_points_assert_audit.py --json     # تقرير JSON كامل لكل قالب
python3 tools/template_service_points_assert_audit.py --check    # خروج 1 لو فيه قالب مكسور
```

التقرير فيه `registered` (224 قالباً مسجلاً) و`consistent`
و`broken` (أسماء المكسورة) و`modern` (كام قالب خاضع
للتدقيق فعلاً) وصف لكل قالب فيه `issues` و`notes`.
القالب القديم أو اللي بره نطاق الأداة ملاحظة مش كسر،
عشان الأدوات الجديدة ما تكسرش تاريخ الريبو؛ الكسر بيتحسب
بس على القوالب الخاضعة للصيغة الحديثة أو قوالب موجة AX.

## `tools/template_variant_limit_sync_audit.py`

تناظر حد variant السقالة: جملة الحد في variant تطابق README والشاشة الرئيسية حرفياً.

```bash
python3 tools/template_variant_limit_sync_audit.py            # تقرير مختصر
python3 tools/template_variant_limit_sync_audit.py --json     # تقرير JSON كامل لكل قالب
python3 tools/template_variant_limit_sync_audit.py --check    # خروج 1 لو فيه قالب مكسور
```

التقرير فيه `registered` (224 قالباً مسجلاً) و`consistent`
و`broken` (أسماء المكسورة) و`modern` (كام قالب خاضع
للتدقيق فعلاً) وصف لكل قالب فيه `issues` و`notes`.
القالب القديم أو اللي بره نطاق الأداة ملاحظة مش كسر،
عشان الأدوات الجديدة ما تكسرش تاريخ الريبو؛ الكسر بيتحسب
بس على القوالب الخاضعة للصيغة الحديثة أو قوالب موجة AX.

## `tools/template_settings_about_limit_audit.py`

حد زر عن التطبيق: إعدادات القالب تعرض جملة حد README حرفياً.

```bash
python3 tools/template_settings_about_limit_audit.py            # تقرير مختصر
python3 tools/template_settings_about_limit_audit.py --json     # تقرير JSON كامل لكل قالب
python3 tools/template_settings_about_limit_audit.py --check    # خروج 1 لو فيه قالب مكسور
```

التقرير فيه `registered` (224 قالباً مسجلاً) و`consistent`
و`broken` (أسماء المكسورة) و`modern` (كام قالب خاضع
للتدقيق فعلاً) وصف لكل قالب فيه `issues` و`notes`.
القالب القديم أو اللي بره نطاق الأداة ملاحظة مش كسر،
عشان الأدوات الجديدة ما تكسرش تاريخ الريبو؛ الكسر بيتحسب
بس على القوالب الخاضعة للصيغة الحديثة أو قوالب موجة AX.

## `tools/template_smoke_calc_args_audit.py`

وسائط حساب الدخان: أول حساب في الدخان بنفس وسائط أول تأكيد وعينة النموذج نفسها.

```bash
python3 tools/template_smoke_calc_args_audit.py            # تقرير مختصر
python3 tools/template_smoke_calc_args_audit.py --json     # تقرير JSON كامل لكل قالب
python3 tools/template_smoke_calc_args_audit.py --check    # خروج 1 لو فيه قالب مكسور
```

التقرير فيه `registered` (224 قالباً مسجلاً) و`consistent`
و`broken` (أسماء المكسورة) و`modern` (كام قالب خاضع
للتدقيق فعلاً) وصف لكل قالب فيه `issues` و`notes`.
القالب القديم أو اللي بره نطاق الأداة ملاحظة مش كسر،
عشان الأدوات الجديدة ما تكسرش تاريخ الريبو؛ الكسر بيتحسب
بس على القوالب الخاضعة للصيغة الحديثة أو قوالب موجة AX.

## `tools/template_home_counter_key_sync_audit.py`

تناظر مفاتيح عدّاد الرئيسية: مفاتيح قراءة العدّاد وآخر عنصر تطابق مفاتيح حفظهما.

```bash
python3 tools/template_home_counter_key_sync_audit.py            # تقرير مختصر
python3 tools/template_home_counter_key_sync_audit.py --json     # تقرير JSON كامل لكل قالب
python3 tools/template_home_counter_key_sync_audit.py --check    # خروج 1 لو فيه قالب مكسور
```

التقرير فيه `registered` (224 قالباً مسجلاً) و`consistent`
و`broken` (أسماء المكسورة) و`modern` (كام قالب خاضع
للتدقيق فعلاً) وصف لكل قالب فيه `issues` و`notes`.
القالب القديم أو اللي بره نطاق الأداة ملاحظة مش كسر،
عشان الأدوات الجديدة ما تكسرش تاريخ الريبو؛ الكسر بيتحسب
بس على القوالب الخاضعة للصيغة الحديثة أو قوالب موجة AX.

## تشغيل الكل مرة واحدة

```bash
for t in facility_template_claim_audit facility_example_coverage_audit template_checklist_toast_sync_audit template_service_points_assert_audit template_variant_limit_sync_audit template_settings_about_limit_audit template_smoke_calc_args_audit template_home_counter_key_sync_audit; do python3 tools/$t.py --check || break; done
```

وكل أدوات `tools/template_*.py` القديمة لسه شغالة على
القوالب الـ224 وبتعدي `--check` — اختبار
`tests/test_waveAX_templates.py` بيشغلها كلها بالتوازي
وبيتحقق إن كل أداة جديدة بتمسك كسراً اصطناعياً متعمداً
في نسخة مؤقتة من قالب `lighthousecare`.
