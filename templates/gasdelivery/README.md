# قالب أنبوبتي — Sahl Template: gasdelivery

قالب توصيل أنابيب: أنابيب ومشاوير وتأمين وطلبات محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-gasdelivery --template gasdelivery
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/gasdelivery.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/gas_order.sahl` ومنطق
  وحسابات نقية في `src/services/gasdelivery.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر متابعة وحسابات محلي، مش خدمة توصيل أنابيب حقيقية ولا طلب أنبوبة ولا ضمان سعر؛ الأرقام تقديراتك أنت.

التفاصيل في [docs/README.md](docs/README.md).
