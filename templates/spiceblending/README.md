# قالب عطّارتي — Sahl Template: spiceblending

قالب خلطات عطارة: توابل وبرطمانات وطحن ووصفات محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-spiceblending --template spiceblending
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/spiceblending.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/spice_blend.sahl` ومنطق
  وحسابات نقية في `src/services/spiceblending.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر متابعة وحسابات محلي، مش محل عطارة حقيقي ولا بيع خلطة ولا ضمان طعم أو علاج؛ الأرقام تقديراتك أنت.

التفاصيل في [docs/README.md](docs/README.md).
