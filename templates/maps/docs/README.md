# توثيق قالب خرائطي

قالب خرائط: أماكن محفوظة بإحداثيات، فتح المكان في تطبيق الخرائط، وحساب مسافة تقريبية بين مدينتين.

## هيكل المشروع

- `sahl.json` — تعريف المشروع ونقطة الدخول والحزمة والصلاحيات
- `config/app.json` — إعدادات التطبيق للنشر
- `src/main.sahl` — نقطة الدخول، فيها كتلة `تطبيق` الوحيدة
  وصفحات وشريط تنقل سفلي
- `src/state.sahl` — حالة مشتركة ومقابض عرض بين الشاشات
- `src/screens/home.sahl` — الشاشة الرئيسية
- `src/screens/details.sahl` — صفحة الأماكن
- `src/screens/settings.sahl` — الإعدادات المحفوظة محلياً
- `src/components/header.sahl` و`src/components/place_card.sahl`
  — مكونات واجهة قابلة لإعادة الاستخدام
- `src/services/storage.sahl` — حفظ/قراءة محلية بمفاتيح مسبوقة
- `src/services/places.sahl` — منطق وحسابات المجال
- `src/models/place.sahl` — نموذج البيانات كصنف
- `src/themes/theme.sahl` — الثيم والألوان
- `design/` توكنز وألوان، `assets/` أصول، `tests/` اختبارات،
  `build/` مخرجات البناء

## التشغيل والبناء

```bash
python3 ../../sahlc.py doctor .
python3 ../../sahlc.py check .
python3 ../../sahlc.py run .
python3 ../../sahlc.py build . -o build/maps.apk
```

الاستيرادات بمسارات نسبية من `src/`، زي
`استورد "screens/home.sahl"`. الشاشات والمكونات دوال بترسم
واجهتها، و`main.sahl` بيندهها جوه الصفحات بالترتيب.

## حدود صريحة

المسافات تقريبية بخط مستقيم من الإحداثيات، مش مسافة طريق ولا ملاحة. فتح الخريطة بيروح لتطبيق الخرائط على الهاتف، ومفيش تتبع موقع شغال في الخلفية في القالب ده.
