# قالب خراطتي — Sahl Template: woodturning

قالب خراطة خشب: قطع مخرطة وأدوات حفر وتشطيب محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-woodturning --template woodturning
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/woodturning.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/turned_piece.sahl` ومنطق
  وحسابات نقية في `src/services/woodturning.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر متابعة وحسابات محلي، مش ورشة خراطة حقيقية ولا طلب قطعة ولا ضمان سلامة مخرطة؛ الأرقام تقديراتك أنت.

التفاصيل في [docs/README.md](docs/README.md).
