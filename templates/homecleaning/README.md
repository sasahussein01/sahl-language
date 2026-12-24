# قالب نظافتي — Sahl Template: homecleaning

قالب تنظيف منازل: زيارات وغرف ومواد وحساب أسبوع محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-homecleaning --template homecleaning
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/homecleaning.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/cleaning_visit.sahl` ومنطق
  وحسابات نقية في `src/services/homecleaning.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر تخطيط وحسابات محلي، مش حجز خدمة حقيقي ولا إرسال عاملة فعلي ولا دفع إلكتروني ولا ضمان نتيجة معتمد؛ الأرقام تقديراتك أنت
ومفيش أي اتصال خارجي بيحصل من القالب ده.

التفاصيل في [docs/README.md](docs/README.md).
