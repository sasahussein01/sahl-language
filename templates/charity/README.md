# قالب تبرعاتي — Sahl Template: charity

قالب تبرعات: حملات وهدف مجمع ونصيب أسرة وعد تنازلي لإغلاق محفوظ محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-charity --template charity
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/charity.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/campaign.sahl` ومنطق
  وحسابات نقية في `src/services/charity.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر تبرعات وحسابات محلي، مش جمع تبرعات رسمي ولا دفع ولا تحويل فلوس؛ أي تبرع حقيقي يروح لجهة موثوقة برا التطبيق.

التفاصيل في [docs/README.md](docs/README.md).
