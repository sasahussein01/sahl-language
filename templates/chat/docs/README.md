# توثيق قالب محادثاتي

قالب محادثة: شاشة شات كاملة باقتراحات وردود محلية، قائمة محادثات وبحث، وعداد رسائل محفوظ على الجهاز.

## هيكل المشروع

- `sahl.json` — تعريف المشروع ونقطة الدخول والحزمة والصلاحيات
- `config/app.json` — إعدادات التطبيق للنشر
- `src/main.sahl` — نقطة الدخول، فيها كتلة `تطبيق` الوحيدة
  وصفحات وشريط تنقل سفلي
- `src/state.sahl` — حالة مشتركة ومقابض عرض بين الشاشات
- `src/screens/home.sahl` — الشاشة الرئيسية
- `src/screens/details.sahl` — صفحة المحادثات
- `src/screens/settings.sahl` — الإعدادات المحفوظة محلياً
- `src/components/header.sahl` و`src/components/chat_card.sahl`
  — مكونات واجهة قابلة لإعادة الاستخدام
- `src/services/storage.sahl` — حفظ/قراءة محلية بمفاتيح مسبوقة
- `src/services/replies.sahl` — منطق وحسابات المجال
- `src/models/message.sahl` — نموذج البيانات كصنف
- `src/themes/theme.sahl` — الثيم والألوان
- `design/` توكنز وألوان، `assets/` أصول، `tests/` اختبارات،
  `build/` مخرجات البناء

## التشغيل والبناء

```bash
python3 ../../sahlc.py doctor .
python3 ../../sahlc.py check .
python3 ../../sahlc.py run .
python3 ../../sahlc.py build . -o build/chat.apk
```

الاستيرادات بمسارات نسبية من `src/`، زي
`استورد "screens/home.sahl"`. الشاشات والمكونات دوال بترسم
واجهتها، و`main.sahl` بيندهها جوه الصفحات بالترتيب.

## حدود صريحة

الردود محلية بقواعد بسيطة على الجهاز، مش ذكاء اصطناعي ومش مراسلة حقيقية بين أجهزة. اربط خدمة مراسلة أو نموذج حقيقي قبل النشر، ومتخزنش محادثات حساسة من غير تشفير.
