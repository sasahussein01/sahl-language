# قالب قرطاسيتي — Sahl Template: stationery

قالب قرطاسية: كشاكيل وأقلام وحقائب مدرسية وباقي طلب محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-stationery --template stationery
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/stationery.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/stationery_order.sahl` ومنطق
  وحسابات نقية في `src/services/stationery.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر متابعة وحسابات محلي، مش محل قرطاسية حقيقي ولا طلب أونلاين ولا دفع؛ الأسعار والأرقام
تقديراتك أنت وبتتحفظ على جهازك بس.

التفاصيل في [docs/README.md](docs/README.md).
