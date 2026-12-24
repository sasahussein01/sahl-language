# قالب صحتي اليومية — Sahl Template: health

قالب صحة: عدّاد أكواب ماء وخطوات محفوظ، مؤشر كتلة جسم وتصنيفه، حالة نبض، وهدف ماء حسب الوزن.

## البداية السريعة

```bash
# إنشاء مشروع جديد من القالب ده
python3 ../../sahlc.py new my-health --template health

# أو تشغيل القالب نفسه بالمفسر وبناء APK
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/health.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` بواجهة Material 3 هادية
  وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/measurement.sahl` ومنطق
  وحسابات نقية في `src/services/health.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

القياسات محفوظة محلياً بعدّادات وآخر قيم، مش سجل طبي ولا مزامنة مع ساعة/جهاز. التصنيفات إرشادية عامة ومش بديل عن طبيب.

التفاصيل في [docs/README.md](docs/README.md).
