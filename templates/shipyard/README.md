# قالب ترسانتي — Sahl Template: shipyard

قالب ترسانة سفن: أحواض جافة ولحام بدن وحساب صاج محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-shipyard --template shipyard
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/shipyard.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/yard_boat.sahl` ومنطق
  وحسابات نقية في `src/services/shipyard.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر تخطيط وحسابات محلي، مش تنفيذ فعلي من التطبيق ولا بناء سفينة فعلي ولا تعاقد صيانة من التطبيق ولا اعتماد ملاحة معتمد؛ الأرقام تقديراتك أنت
ومفيش أي اتصال خارجي بيحصل من القالب ده.

التفاصيل في [docs/README.md](docs/README.md).
