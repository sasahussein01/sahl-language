# قالب بوصلتي — Sahl Template: orienteering

قالب ملاحة بالبوصلة: مسارات ونقاط تحكم واتجاهات وأزمنة محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-orienteering --template orienteering
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/orienteering.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/compass_route.sahl` ومنطق
  وحسابات نقية في `src/services/orienteering.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر تخطيط وحسابات محلي، مش لعبة جاهزة للعب ولا تحديد موقع فعلي ولا بوصلة حية من الجهاز ولا خريطة ملاحة رسمية؛ الأرقام تقديراتك أنت
ومفيش أي اتصال خارجي بيحصل من القالب ده.

التفاصيل في [docs/README.md](docs/README.md).
