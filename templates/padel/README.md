# قالب بادلتي — Sahl Template: padel

قالب بادل: مباريات وملاعب زجاجية وحساب ساعات لعب محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-padel --template padel
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/padel.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/padel_match.sahl` ومنطق
  وحسابات نقية في `src/services/padel.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر تخطيط وحسابات محلي، مش تنفيذ فعلي من التطبيق ولا حجز ملعب بادل فعلي ولا لعب مباراة من التطبيق ولا تصنيف لاعب رسمي؛ الأرقام تقديراتك أنت
ومفيش أي اتصال خارجي بيحصل من القالب ده.

التفاصيل في [docs/README.md](docs/README.md).
