# قالب غسلتي — Sahl Template: carwash

قالب مغسلة عربيات: غسلات وشمع وتلميع فوانيس وحساب وردية محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-carwash --template carwash
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/carwash.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/wash_order.sahl` ومنطق
  وحسابات نقية في `src/services/carwash.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر تخطيط وحسابات محلي، مش حجز خدمة حقيقي ولا غسيل عربية فعلي من التطبيق ولا دفع إلكتروني ولا ضمان عدم خدش معتمد؛ الأرقام تقديراتك أنت
ومفيش أي اتصال خارجي بيحصل من القالب ده.

التفاصيل في [docs/README.md](docs/README.md).
