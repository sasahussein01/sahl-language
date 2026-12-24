# قالب وظيفتي — Sahl Template: jobs

قالب وظائف: تقديمات ومقابلات ونقاط بحث محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-jobs --template jobs
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/jobs.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/opportunity.sahl` ومنطق
  وحسابات نقية في `src/services/jobs.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر بحث عن شغل محلي، مش منصة توظيف ولا تقديم رسمي ولا وعد بوظيفة؛ قدم دايماً من المصدر الرسمي للشركة.

التفاصيل في [docs/README.md](docs/README.md).
