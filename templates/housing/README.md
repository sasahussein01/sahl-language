# قالب سكني — Sahl Template: housing

قالب سكن: قسط شهري ومقدم شقة ومساحة غرفة وعد تنازلي لمعاينة محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-housing --template housing
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/housing.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/apartment.sahl` ومنطق
  وحسابات نقية في `src/services/housing.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر حسابات ومتابعة سكن محلي، مش سمسرة ولا حجز شقة ولا عقد إيجار أو بيع رسمي؛ أي اتفاق يتوثق عند المختص.

التفاصيل في [docs/README.md](docs/README.md).
