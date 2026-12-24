# توثيق قالب ملاحظاتي

قالب ملاحظات: كتابة وحفظ ملاحظة محلياً بوسوم، بحث، عد كلمات وملخص قصير، وقائمة ملاحظات عينة.

## هيكل المشروع

- `sahl.json` — تعريف المشروع ونقطة الدخول والحزمة والصلاحيات
- `config/app.json` — إعدادات التطبيق للنشر
- `src/main.sahl` — نقطة الدخول، فيها كتلة `تطبيق` الوحيدة
  وصفحات وشريط تنقل سفلي
- `src/state.sahl` — حالة مشتركة ومقابض عرض بين الشاشات
- `src/screens/home.sahl` — الشاشة الرئيسية
- `src/screens/details.sahl` — صفحة كل الملاحظات
- `src/screens/settings.sahl` — الإعدادات المحفوظة محلياً
- `src/components/header.sahl` و`src/components/note_card.sahl`
  — مكونات واجهة قابلة لإعادة الاستخدام
- `src/services/storage.sahl` — حفظ/قراءة محلية بمفاتيح مسبوقة
- `src/services/notes.sahl` — منطق وحسابات المجال
- `src/models/note.sahl` — نموذج البيانات كصنف
- `src/themes/theme.sahl` — الثيم والألوان
- `design/` توكنز وألوان، `assets/` أصول، `tests/` اختبارات،
  `build/` مخرجات البناء

## التشغيل والبناء

```bash
python3 ../../sahlc.py doctor .
python3 ../../sahlc.py check .
python3 ../../sahlc.py run .
python3 ../../sahlc.py build . -o build/notes.apk
```

الاستيرادات بمسارات نسبية من `src/`، زي
`استورد "screens/home.sahl"`. الشاشات والمكونات دوال بترسم
واجهتها، و`main.sahl` بيندهها جوه الصفحات بالترتيب.

## حدود صريحة

الحفظ محلي على الجهاز بس، مش مزامنة سحابية ومفيش نسخ احتياطي تلقائي. لو عايز مزامنة اربط خدمة حقيقية مع تشفير وحسابات مستخدمين.
