# قالب ملاحتي — Sahl Template: saltworks

قالب ملاحات: أحواض تبخير وملح خام وحصاد موسمي وحساب إنتاج محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-saltworks --template saltworks
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/saltworks.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/salt_pan.sahl` ومنطق
  وحسابات نقية في `src/services/saltworks.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر تخطيط وحسابات محلي، مش تنفيذ فعلي من التطبيق ولا حصاد ملح فعلي ولا بيع ملح من التطبيق ولا تحليل جودة معتمد؛ الأرقام تقديراتك أنت
ومفيش أي اتصال خارجي بيحصل من القالب ده.

التفاصيل في [docs/README.md](docs/README.md).
