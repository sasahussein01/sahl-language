# قالب عربيتي — Sahl Template: car

قالب عربية: تفويلات واستهلاك بنزين، تكلفة رحلة، كيلومترات لحد الصيانة وحالة زيت ونسبة خزان.

## البداية السريعة

```bash
# إنشاء مشروع جديد من القالب ده
python3 ../../sahlc.py new my-car --template car

# أو تشغيل القالب نفسه بالمفسر وبناء APK
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/car.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` بواجهة Material 3 هادية
  وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/maintenance.sahl` ومنطق
  وحسابات نقية في `src/services/car.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده مش بيتصل بعربيتك ولا تتبع GPS ولا قراءة حساسات؛ الأرقام بتدخلها يدوياً وبتتحفظ محلياً بس.

التفاصيل في [docs/README.md](docs/README.md).
