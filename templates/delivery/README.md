# قالب توصيلي — Sahl Template: delivery

قالب توصيل: تكلفة طلب ووقت تقديري ونقاط طلبات محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-delivery --template delivery
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/delivery.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/order.sahl` ومنطق
  وحسابات نقية في `src/services/delivery.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر طلبات وحساب تكلفة محلي، مش تطبيق توصيل حقيقي ولا دفع ولا تتبع مندوب؛ أكد أي طلب مع المطعم نفسه.

التفاصيل في [docs/README.md](docs/README.md).
