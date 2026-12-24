# قالب مجوهراتي — Sahl Template: jewelry

قالب مجوهرات: وزن ذهب وقيمته ومصنعية وعلب مخمل محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-jewelry --template jewelry
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/jewelry.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/jewelry_order.sahl` ومنطق
  وحسابات نقية في `src/services/jewelry.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر متابعة وحسابات محلي، مش محل مجوهرات حقيقي ولا تسعير ذهب رسمي ولا شراء؛ الأرقام تقديراتك أنت.

التفاصيل في [docs/README.md](docs/README.md).
