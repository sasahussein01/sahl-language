# قالب زجاجي — Sahl Template: glassblowing

قالب نفخ زجاج: قطع وأفران وتغليف وكسر متابع محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-glassblowing --template glassblowing
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/glassblowing.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/glass_piece.sahl` ومنطق
  وحسابات نقية في `src/services/glassblowing.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر متابعة وحسابات محلي، مش ورشة زجاج حقيقية ولا حجز فرن ولا ضمان عدم الكسر؛ الأرقام تقديراتك أنت.

التفاصيل في [docs/README.md](docs/README.md).
