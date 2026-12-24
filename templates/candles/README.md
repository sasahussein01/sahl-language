# قالب شموعي — Sahl Template: candles

قالب شموع: شمع وفتائل وعطر وعلب هدايا محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-candles --template candles
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/candles.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/candle_batch.sahl` ومنطق
  وحسابات نقية في `src/services/candles.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر متابعة وحسابات محلي، مش مصنع شموع حقيقي ولا بيع ولا ضمان زمن احتراق؛ الأرقام تقديراتك أنت.

التفاصيل في [docs/README.md](docs/README.md).
