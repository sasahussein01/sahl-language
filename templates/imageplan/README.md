# قالب تخيلي — Sahl Template: imageplan

قالب تخطيط صور مولدة: مشاهد ونسخ ومساحة واختيار محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-imageplan --template imageplan
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/imageplan.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/image_brief.sahl` ومنطق
  وحسابات نقية في `src/services/imageplan.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر تخطيط وحسابات محلي، مش نموذج ذكاء اصطناعي حقيقي ولا توليد صور فعلي ولا رسم بالذكاء الاصطناعي ولا حقوق استخدام مضمونة؛ الأرقام تقديراتك أنت
ومفيش أي اتصال خارجي بيحصل من القالب ده.

التفاصيل في [docs/README.md](docs/README.md).
