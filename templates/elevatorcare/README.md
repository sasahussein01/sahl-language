# قالب مصعدي — Sahl Template: elevatorcare

قالب صيانة مصاعد: زيارات وأعطال وقطع غيار وفحوص أمان محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-elevatorcare --template elevatorcare
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/elevatorcare.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/elevator_visit.sahl` ومنطق
  وحسابات نقية في `src/services/elevatorcare.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر تخطيط وحسابات محلي، مش حجز خدمة حقيقي ولا صيانة مصعد فعلية ولا اعتماد أمان رسمي ولا إنقاذ محبوسين؛ الأرقام تقديراتك أنت
ومفيش أي اتصال خارجي بيحصل من القالب ده.

التفاصيل في [docs/README.md](docs/README.md).
