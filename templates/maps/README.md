# قالب خرائطي — Sahl Template: maps

قالب خرائط: أماكن محفوظة بإحداثيات، فتح المكان في تطبيق الخرائط، وحساب مسافة تقريبية بين مدينتين.

## البداية السريعة

```bash
# إنشاء مشروع جديد من القالب ده
python3 ../../sahlc.py new my-maps --template maps

# أو تشغيل القالب نفسه بالمفسر وبناء APK
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/maps.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية والأماكن وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/place.sahl` ومنطق
  وحسابات نقية في `src/services/places.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `ocean` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

المسافات تقريبية بخط مستقيم من الإحداثيات، مش مسافة طريق ولا ملاحة. فتح الخريطة بيروح لتطبيق الخرائط على الهاتف، ومفيش تتبع موقع شغال في الخلفية في القالب ده.

التفاصيل في [docs/README.md](docs/README.md).
