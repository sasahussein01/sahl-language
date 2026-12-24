# دليل أدوات موجة L — لوحات وتخزين وصلاحيات وتعقيد وتغطية وثائق

خمس أدوات تدقيق قراءة فقط، كلها بتشتغل من جذر الريبو
وبترجع كود خروج 1 مع `--check` لو لقت كسر، و`--json`
لبلاغ مقروء آلياً. ولا واحدة بتكتب أو بتلمس الشبكة.

## لوحات الألوان

```bash
python3 tools/template_palette_audit.py --check
```

بيحسب لكل قالب مسجل تباين WCAG للون الأساسي على السطح
(الحد 4.5) وتباين النص على الخلفية (الحد 7) وتشبع HSV
للأساسي (السقف 0.75، حارس ضد النيون والبنفسجي الصارخ).
الأساسي المكرر بين قالبين بيظهر في البلاغ كملاحظة بس،
لأن قوالب قديمة بتتشارك ألواناً عن قصد. شغله بعد أي
تعديل في `design/tokens.json`.

## عزل مفاتيح التخزين

```bash
python3 tools/template_storage_key_audit.py --check
```

بيتأكد إن خدمة تخزين كل قالب بتسبق المفاتيح باسم القالب
(`tailoring_` مثلاً)، وبيجمع المفاتيح المستعملة فعلاً في
`src/`، وبيكشف أي تصادم مفتاح كامل بين قالبين. المفاتيح
العامة زي «اشعارات» و«اهتزاز» آمنة لأن البادئة بتعزلها.
شغله بعد إضافة أي `احفظ_قيمة/اقرا_قيمة` جديدة.

## اتساق الصلاحيات

```bash
python3 tools/template_permission_audit.py --check
```

الصلاحيات معلنة في ثلاثة أماكن: `sahl.json` و
`config/app.json` وسطور `صلاحية "..."` في `src/main.sahl`.
الأداة بتقارن المجموعات الثلاث وبتبلغ الاختلاف بالاسم،
وبتعرض توزيع الصلاحيات على القوالب كلها عشان أي صلاحية
زايدة أو نادرة تبان. شغله بعد أي تعديل صلاحيات.

## تعقيد برامج الأمثلة

```bash
python3 tools/example_complexity_audit.py --check
python3 tools/example_complexity_audit.py --min-chars 60
```

لكل برنامج في `examples/programs*` بيعد أسطر وحروف الكود
والدوال والفروع والحلقات ونداءات `اطبع`. البرنامج النحيف
(كود أقل من 30 حرفاً أو من غير `اطبع`) حشو مش مثال،
و`--check` بيفشل لو ظهر. البرامج الكثيفة في سطرين زي
`programs10` مش نحيفة لأن القياس بالحروف مش بالأسطر.

## تغطية وثائق الموجات

```bash
python3 tools/docs_wave_coverage.py --check
```

بيجرد `docs/*.md` وبيصنفها موجة/دليل/باقي، وبيكشف
الوثيقة اليتيمة اللي ولا وثيقة تانية بتشاور عليها بالاسم.
أول تشغيل لقى 16 يتيمة (وثائق موجات 41 و42 وH وF وG وI
وJ وغيرها) واتربطت كلها من `docs/guides-index.md`.
شغله بعد إضافة أي وثيقة جديدة واربطها من الفهرس.

## ترتيب مقترح قبل التسليم

```bash
python3 tools/template_palette_audit.py --check
python3 tools/template_storage_key_audit.py --check
python3 tools/template_permission_audit.py --check
python3 tools/example_complexity_audit.py --check
python3 tools/docs_wave_coverage.py --check
python3 tests/test_waveL_templates.py
```
