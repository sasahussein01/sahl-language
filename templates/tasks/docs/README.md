# توثيق قالب مهامي اليومية

قالب مهام: إضافة مهمة بأولوية، إنجاز وعدّاد تقدم محفوظ، نقاط أولوية، وتصفية حسب الأولوية.

## هيكل المشروع

- `sahl.json` — تعريف المشروع ونقطة الدخول والحزمة والصلاحيات
- `config/app.json` — إعدادات التطبيق للنشر
- `src/main.sahl` — نقطة الدخول، فيها كتلة `تطبيق` الوحيدة
  وصفحات وشريط تنقل سفلي
- `src/state.sahl` — حالة مشتركة ومقابض عرض بين الشاشات
- `src/screens/home.sahl` — الشاشة الرئيسية
- `src/screens/details.sahl` — صفحة الأولويات
- `src/screens/settings.sahl` — الإعدادات المحفوظة محلياً
- `src/components/header.sahl` و`src/components/task_card.sahl`
  — مكونات واجهة قابلة لإعادة الاستخدام
- `src/services/storage.sahl` — حفظ/قراءة محلية بمفاتيح مسبوقة
- `src/services/tasks.sahl` — منطق وحسابات المجال
- `src/models/task.sahl` — نموذج البيانات كصنف
- `src/themes/theme.sahl` — الثيم والألوان
- `design/` توكنز وألوان، `assets/` أصول، `tests/` اختبارات،
  `build/` مخرجات البناء

## التشغيل والبناء

```bash
python3 ../../sahlc.py doctor .
python3 ../../sahlc.py check .
python3 ../../sahlc.py run .
python3 ../../sahlc.py build . -o build/tasks.apk
```

الاستيرادات بمسارات نسبية من `src/`، زي
`استورد "screens/home.sahl"`. الشاشات والمكونات دوال بترسم
واجهتها، و`main.sahl` بيندهها جوه الصفحات بالترتيب.

## حدود صريحة

المهام محفوظة محلياً بعدّاد وآخر مهمة، مش قاعدة بيانات مهام كاملة ولا مزامنة بين أجهزة. وسّع النموذج والتخزين لو محتاج قوائم كاملة وتذكيرات.
