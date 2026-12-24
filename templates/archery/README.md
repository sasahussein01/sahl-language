# قالب رميتي — Sahl Template: archery

قالب رماية بالقوس: أسهم وجولات وأهداف ورقية وجعبات محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-archery --template archery
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/archery.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/archery_round.sahl` ومنطق
  وحسابات نقية في `src/services/archery.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر متابعة وحسابات محلي، مش نادي رماية حقيقي ولا حجز ميدان ولا إرشاد سلامة؛ الأرقام تقديراتك أنت.

التفاصيل في [docs/README.md](docs/README.md).
