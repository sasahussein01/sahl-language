# قالب تحليتي — Sahl Template: desalination

قالب محطة تحلية: أغشية تناضح وخزانات وملوحة وحساب إنتاج محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-desalination --template desalination
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/desalination.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/desal_unit.sahl` ومنطق
  وحسابات نقية في `src/services/desalination.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر تخطيط وحسابات محلي، مش تنفيذ فعلي من التطبيق ولا تحلية مياه فعلية ولا بيع مياه من التطبيق ولا تحليل ملوحة معتمد؛ الأرقام تقديراتك أنت
ومفيش أي اتصال خارجي بيحصل من القالب ده.

التفاصيل في [docs/README.md](docs/README.md).
