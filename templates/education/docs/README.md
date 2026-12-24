# توثيق قالب تعليمي

قالب تعليم: دروس بمواد ودقائق، جلسات مذاكرة وعدّاد تقدم محفوظ، واختبار قصير بنقاط وتقدير من درجة.

## هيكل المشروع

- `sahl.json` — تعريف المشروع ونقطة الدخول والحزمة والصلاحيات
- `config/app.json` — إعدادات التطبيق للنشر
- `src/main.sahl` — نقطة الدخول، فيها كتلة `تطبيق` الوحيدة
  وصفحات وشريط تنقل سفلي
- `src/state.sahl` — حالة مشتركة ومقابض عرض بين الشاشات
- `src/screens/home.sahl` — الشاشة الرئيسية
- `src/screens/details.sahl` — صفحة الاختبار
- `src/screens/settings.sahl` — الإعدادات المحفوظة محلياً
- `src/components/header.sahl` و`src/components/lesson_card.sahl`
  — مكونات واجهة قابلة لإعادة الاستخدام
- `src/services/storage.sahl` — حفظ/قراءة محلية بمفاتيح مسبوقة
- `src/services/learning.sahl` — منطق وحسابات المجال
- `src/models/lesson.sahl` — نموذج البيانات كصنف
- `src/themes/theme.sahl` — الثيم والألوان
- `design/` توكنز وألوان، `assets/` أصول، `tests/` اختبارات،
  `build/` مخرجات البناء

## التشغيل والبناء

```bash
python3 ../../sahlc.py doctor .
python3 ../../sahlc.py check .
python3 ../../sahlc.py run .
python3 ../../sahlc.py build . -o build/education.apk
```

الاستيرادات بمسارات نسبية من `src/`، زي
`استورد "screens/home.sahl"`. الشاشات والمكونات دوال بترسم
واجهتها، و`main.sahl` بيندهها جوه الصفحات بالترتيب.

## حدود صريحة

الدروس والأسئلة عينة محلية للعرض، مش منهج معتمد ولا شهادات. اربط محتوى تعليمي حقيقي وحسابات طلاب قبل النشر كمدرسة أو منصة.
