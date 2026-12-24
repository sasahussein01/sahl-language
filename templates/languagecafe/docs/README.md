# توثيق قالب مقهى لغتي

قالب مقهى اللغة: جلسات محادثة ومفردات جديدة محفوظة محلياً.

## هيكل المشروع

- `sahl.json` — تعريف المشروع ونقطة الدخول والحزمة والصلاحيات
- `config/app.json` — إعدادات التطبيق للنشر
- `src/main.sahl` — نقطة الدخول، فيها كتلة `تطبيق` الوحيدة
  وصفحات وشريط تنقل سفلي
- `src/state.sahl` — حالة مشتركة ومقابض عرض بين الشاشات
- `src/screens/home.sahl` — الشاشة الرئيسية
- `src/screens/details.sahl` — صفحة التفاصيل والتقدم
- `src/screens/settings.sahl` — الإعدادات المحفوظة محلياً
- `src/components/header.sahl` و`src/components/language_session_card.sahl`
  — مكونات واجهة قابلة لإعادة الاستخدام
- `src/services/storage.sahl` — حفظ/قراءة محلية بمفاتيح مسبوقة
- `src/services/languagecafe.sahl` — منطق وحسابات المجال
- `src/models/language_session.sahl` — نموذج البيانات كصنف
- `src/themes/theme.sahl` — الثيم والألوان
- `design/` توكنز وألوان، `assets/` أصول، `tests/` اختبارات،
  `build/` مخرجات البناء

## التشغيل والبناء

```bash
python3 ../../sahlc.py doctor .
python3 ../../sahlc.py check .
python3 ../../sahlc.py run .
python3 ../../sahlc.py build . -o build/languagecafe.apk
```

## حدود صريحة

ده دفتر تخطيط وحسابات محلي، مش تنفيذ فعلي من التطبيق ولا تعليم لغة فعلي ولا حجز معلم من التطبيق ولا شهادة لغة معتمدة؛ الأرقام تقديراتك أنت.
