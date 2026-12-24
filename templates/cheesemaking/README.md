# قالب جبنتي — Sahl Template: cheesemaking

قالب صناعة جبن: لبن ومنفحة وتعتيق قوالب محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-cheesemaking --template cheesemaking
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/cheesemaking.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/cheese_wheel.sahl` ومنطق
  وحسابات نقية في `src/services/cheesemaking.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر متابعة وحسابات محلي، مش معمل ألبان حقيقي ولا بيع جبن ولا ضمان سلامة غذاء؛ الأرقام تقديراتك أنت.

التفاصيل في [docs/README.md](docs/README.md).
