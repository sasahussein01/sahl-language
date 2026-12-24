# قالب محمصتي — Sahl Template: roastery

قالب تحميص قهوة: بن أخضر ودرجات تحميص وتعبئة محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-roastery --template roastery
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/roastery.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/coffee_batch.sahl` ومنطق
  وحسابات نقية في `src/services/roastery.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر متابعة وحسابات محلي، مش محمصة قهوة حقيقية ولا بيع بن ولا ضمان طعم؛ الأرقام تقديراتك أنت.

التفاصيل في [docs/README.md](docs/README.md).
