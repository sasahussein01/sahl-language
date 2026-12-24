# قالب فرحي — Sahl Template: wedding

قالب فرح: تكلفة ضيوف وطاولات وميزانية متبقية وعربون قاعة محفوظ محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-wedding --template wedding
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/wedding.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/wedding_plan.sahl` ومنطق
  وحسابات نقية في `src/services/wedding.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده مخطط تجهيز وحسابات محلي، مش حجز قاعة ولا عقد مع مورد ولا دفع؛ أي اتفاق يتوثق برا التطبيق.

التفاصيل في [docs/README.md](docs/README.md).
