# دليل أدوات موجة T

خمس أدوات تدقيق جديدة للقوالب وبرامج الأمثلة. كلها
بتقبل `--json` لتقرير منظم و`--check` لكود خروج 1 عند
الكسر، وبتشتغل من جذر الريبو من غير شبكة.

## اتساق variant السقالة مع القرص

```bash
python3 tools/template_variant_home_audit.py [--json] [--check] [--strict]
```

بيقارن `_VARIANTS` في السقالة بشجرة كل قالب: العنوان
مقابل `nameAr`، الصلاحيات مقابل المانيفست، ومفاتيح
تخزين home الـvariant مقابل شاشة home على القرص.
اختلافات القوالب الأساسية القديمة (13 قالباً) ملاحظات
مش كسور، و`--strict` بيفشل عليها. الكسر الصريح: غياب
الـvariant أو المانيفست أو شاشة home.

## الحدود الصريحة

```bash
python3 tools/template_honest_limit_audit.py [--json] [--check]
```

كل قالب لازم يعلن في README جملة حد «مش/مفيش ...» بتقول
اللي مش بيعمله، والجملة لازم تكون مميزة حرفياً — تكرارها
بين قالبين نسخ مقنّع وبيتكسر. غياب عنوان «حدود صريحة»
في README أو docs ملاحظة.

## الأيقونة والتدرج

```bash
python3 tools/template_icon_gradient_audit.py [--json] [--check]
```

تدرج أيقونة `sahl.json` لازم يساوي `[accent, accentSoft]`
من `design/tokens.json` بالترتيب، وحرف الأيقونة حرف
واحد، و`accent` في `config/app.json` يطابق التوكنز،
وأيقونة SVG تحمل اللونين. بيبلغ كمان عدد الألوان
الأساسية المميزة عبر القوالب (60 حالياً).

## استيرادات برامج الأمثلة

```bash
python3 tools/example_program_import_audit.py [--json] [--check]
```

كل برنامج في `examples/programs*` بيستورد ملفاً نسبياً
لازم الاستيراد يتحل لملف موجود — من مجلد البرنامج، أو
من جذر الريبو لاستيرادات المكتبة القياسية
(`stdlib/...`) — والبرنامج يستخدم دالة واحدة على الأقل
من الملف المستورد. استيراد زينة أو مسار مكسور بيكسّر
`--check`.

## قوائم التجهيز

```bash
python3 tools/template_checklist_audit.py [--json] [--check]
```

عناصر `عنصر_قائمة` في شاشة home لازم تكون مميزة جوه
القالب وبين القوالب كلها. القوالب من غير قائمة تجهيز
ملاحظة مش كسر.

## تشغيل الكل قبل التسليم

```bash
for t in template_variant_home_audit template_honest_limit_audit \
         template_icon_gradient_audit example_program_import_audit \
         template_checklist_audit; do
  python3 tools/$t.py --check || echo "كسر في $t"
done
```
