# قالب تدويري — Sahl Template: recycling

قالب إعادة تدوير: فرز بلاستيك وورق ومعادن وحساب كيلوات محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-recycling --template recycling
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/recycling.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/recycle_bag.sahl` ومنطق
  وحسابات نقية في `src/services/recycling.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر تخطيط وحسابات محلي، مش تنفيذ فعلي من التطبيق ولا جمع مخلفات فعلي ولا بيع خردة من التطبيق ولا شهادة بيئة معتمدة؛ الأرقام تقديراتك أنت
ومفيش أي اتصال خارجي بيحصل من القالب ده.

التفاصيل في [docs/README.md](docs/README.md).
