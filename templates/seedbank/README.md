# قالب بذرتي — Sahl Template: seedbank

قالب بنك بذور: أصناف بلدية وحفظ جاف وحساب إنبات محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-seedbank --template seedbank
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/seedbank.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/seed_variety.sahl` ومنطق
  وحسابات نقية في `src/services/seedbank.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر تخطيط وحسابات محلي، مش تنفيذ فعلي من التطبيق ولا توزيع بذور فعلي ولا بيع تقاوي من التطبيق ولا اعتماد صنف رسمي؛ الأرقام تقديراتك أنت
ومفيش أي اتصال خارجي بيحصل من القالب ده.

التفاصيل في [docs/README.md](docs/README.md).
