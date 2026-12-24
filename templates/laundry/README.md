# قالب مغسلتي — Sahl Template: laundry

قالب مغسلة: تكلفة كيلو وأكياس ودورات غسالة وكي قطع محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-laundry --template laundry
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/laundry.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/laundry_order.sahl` ومنطق
  وحسابات نقية في `src/services/laundry.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر طلبات وحسابات محلي، مش مغسلة حقيقية ولا استلام وتسليم ولا دفع؛ الأسعار تقديراتك أنت.

التفاصيل في [docs/README.md](docs/README.md).
