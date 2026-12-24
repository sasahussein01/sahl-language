# قالب سبحتي — Sahl Template: prayerbeads

قالب سبح: خرز وخيوط وشراشيب وفواصل محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-prayerbeads --template prayerbeads
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/prayerbeads.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/bead_string.sahl` ومنطق
  وحسابات نقية في `src/services/prayerbeads.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر متابعة وحسابات محلي، مش محل سبح حقيقي ولا بيع سبحة ولا ضمان خامة؛ الأرقام تقديراتك أنت.

التفاصيل في [docs/README.md](docs/README.md).
