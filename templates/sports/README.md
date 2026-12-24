# قالب رياضتي — Sahl Template: sports

قالب رياضة: نقاط فريق وفارق أهداف وعد تنازلي لمباراة محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-sports --template sports
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/sports.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/team.sahl` ومنطق
  وحسابات نقية في `src/services/sports.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر متابعة رياضية محلي، مش بث مباريات ولا نتائج مباشرة ولا مراهنات؛ أكد أي ميعاد من مصدره الرسمي.

التفاصيل في [docs/README.md](docs/README.md).
