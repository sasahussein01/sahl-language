# قالب صيدي — Sahl Template: fishing

قالب صيد: وزن صيد وطعم بخطافات وخيط ورحلات قارب محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-fishing --template fishing
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/fishing.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/fishing_trip.sahl` ومنطق
  وحسابات نقية في `src/services/fishing.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر متابعة وحسابات محلي، مش رحلة صيد حقيقية ولا حجز قارب ولا تصريح صيد؛ الأرقام تقديراتك أنت.

التفاصيل في [docs/README.md](docs/README.md).
