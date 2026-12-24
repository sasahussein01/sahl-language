# توثيق قالب تطبيقي

قالب تطبيق عام متعدد الصفحات: رئيسية واستكشف وإعدادات، شريط تنقل سفلي، وحوار تأكيد — كلها بالمكونات الحالية.

## هيكل المشروع

- `sahl.json` — تعريف المشروع ونقطة الدخول والحزمة
- `config/app.json` — إعدادات التطبيق (اسم، إصدار، صلاحيات، ثيم)
- `src/main.sahl` — نقطة الدخول، فيها بلوك `تطبيق` الوحيد
- `src/screens/home.sahl` — الشاشة الرئيسية
- `src/screens/explore.sahl` و`src/screens/settings.sahl` — صفحتا استكشف والإعدادات
- `src/components/bottom_nav.sahl` — شريط التنقل السفلي بالنمط الحالي
- `src/components/header.sahl` — الترويسة المشتركة
- `src/services/storage.sahl` — الحفظ والقراءة والحسابات النقية
- `src/models/item.sahl` — نموذج البيانات كصنف
- `src/themes/theme.sahl` — متغيرات ألوان وشكل الثيم
- `design/` — توكنز وألوان القالب
- `assets/` — أيقونات وحركة وأصول
- `tests/test_main.sahl` — اختبارات منطق النموذج والتخزين
- `build/` — مخرجات البناء وشرحها

## التشغيل والبناء

```bash
python3 ../../sahlc.py run src/main.sahl
python3 ../../sahlc.py build src/main.sahl -o build/app.apk
```

الاستيرادات بين الملفات بمسارات نسبية من `src/`، زي
`استورد "screens/home.sahl"`. الشاشات والمكونات دوال بترسم
واجهتها، و`main.sahl` بيندهها جوه `تطبيق` بالترتيب.

## التطوير

1. عدّل الشاشة في `src/screens/` والمنطق في `services/` و`models/`.
2. شغّل اختبارات المنطق قبل البناء.
3. ابنِ APK وجرّبه على هاتف حقيقي قبل اعتباره نهائي.

## شجرة كاملة (موجة 40)

القالب بقى شجرة كاملة بالهيكل القياسي: 3 صفحات (رئيسية
وتفاصيل وإعدادات) وشريط تنقل، `src/state.sahl`، خدمة مجال
`src/services/app.sahl`، بطاقة مجال
`src/components/item_card.sahl`، واختبار دخان
`tests/smoke.sahl` جنب اختبارات المنطق. إنشاء مشروع منه:
`python3 ../../sahlc.py new my-app --template app`.
