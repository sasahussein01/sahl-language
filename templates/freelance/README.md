# قالب شغلي الحر — Sahl Template: freelance

قالب عمل حر: أجر مشروع وصافي بعد عمولة وساعات أسبوع وعد تنازلي لتسليم محفوظ محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-freelance --template freelance
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/freelance.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/project.sahl` ومنطق
  وحسابات نقية في `src/services/freelance.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر مشاريع وحسابات محلي، مش منصة عمل حر ولا دفع ولا عقد رسمي؛ أي اتفاق مع عميل يتوثق بينكم برا التطبيق.

التفاصيل في [docs/README.md](docs/README.md).
