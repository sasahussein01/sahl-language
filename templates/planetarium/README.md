# قالب قبتي — Sahl Template: planetarium

قالب قبة سماوية: عروض نجوم ومقاعد قبة وتلسكوبات وحساب زيارات محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-planetarium --template planetarium
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/planetarium.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/planetarium_show.sahl` ومنطق
  وحسابات نقية في `src/services/planetarium.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر تخطيط وحسابات محلي، مش تنفيذ فعلي من التطبيق ولا عرض قبة فعلي ولا حجز مقعد من التطبيق ولا رصد فلكي معتمد؛ الأرقام تقديراتك أنت
ومفيش أي اتصال خارجي بيحصل من القالب ده.

التفاصيل في [docs/README.md](docs/README.md).
