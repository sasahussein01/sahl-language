# قالب معشقي — Sahl Template: stainedglass

قالب زجاج معشق: لوحات وقطع ملونة ولحام رصاص محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-stainedglass --template stainedglass
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/stainedglass.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/stained_panel.sahl` ومنطق
  وحسابات نقية في `src/services/stainedglass.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر متابعة وحسابات محلي، مش ورشة زجاج معشق حقيقية ولا طلب لوحة ولا ضمان ثبات لحام؛ الأرقام تقديراتك أنت.

التفاصيل في [docs/README.md](docs/README.md).
