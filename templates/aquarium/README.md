# قالب حوضي — Sahl Template: aquarium

قالب أحواض سمك زينة: ماء وفلتر وسمك وصيانة محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-aquarium --template aquarium
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/aquarium.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/fish_tank.sahl` ومنطق
  وحسابات نقية في `src/services/aquarium.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر متابعة وحسابات محلي، مش محل سمك زينة حقيقي ولا بيع سمك ولا ضمان صحة ماء؛ الأرقام تقديراتك أنت.

التفاصيل في [docs/README.md](docs/README.md).
