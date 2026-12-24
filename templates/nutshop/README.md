# قالب مكسراتي — Sahl Template: nutshop

قالب مكسرات وتسالي: أكياس وتحمص وخلطات وحساب موسم محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-nutshop --template nutshop
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/nutshop.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/nut_bag.sahl` ومنطق
  وحسابات نقية في `src/services/nutshop.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر تخطيط وحسابات محلي، مش حجز خدمة حقيقي ولا بيع مكسرات فعلي ولا توصيل أكياس ولا ضمان جودة تحميص؛ الأرقام تقديراتك أنت
ومفيش أي اتصال خارجي بيحصل من القالب ده.

التفاصيل في [docs/README.md](docs/README.md).
