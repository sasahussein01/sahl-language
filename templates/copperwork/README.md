# قالب نحاسي — Sahl Template: copperwork

قالب نحاسيات: صواني وأباريق ونقش يدوي محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-copperwork --template copperwork
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/copperwork.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/copper_piece.sahl` ومنطق
  وحسابات نقية في `src/services/copperwork.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر متابعة وحسابات محلي، مش ورشة نحاس حقيقية ولا طلب صينية ولا ضمان خامة؛ الأرقام تقديراتك أنت.

التفاصيل في [docs/README.md](docs/README.md).
