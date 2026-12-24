# قالب خياطتي — Sahl Template: tailoring

قالب خياطة: قماش فستان وأزرار وخيط وباقي عربون محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-tailoring --template tailoring
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/tailoring.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/garment_order.sahl` ومنطق
  وحسابات نقية في `src/services/tailoring.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر متابعة وحسابات محلي، مش محل خياطة حقيقي ولا حجز موعد قياس ولا دفع عربون؛ الأسعار والأرقام
تقديراتك أنت وبتتحفظ على جهازك بس.

التفاصيل في [docs/README.md](docs/README.md).
