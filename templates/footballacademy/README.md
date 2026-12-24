# قالب أكاديميتي — Sahl Template: footballacademy

قالب أكاديمية كورة: ماتشات تدريب وفرق ناشئين وحساب ملعب محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-footballacademy --template footballacademy
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/footballacademy.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/training_match.sahl` ومنطق
  وحسابات نقية في `src/services/footballacademy.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر تخطيط وحسابات محلي، مش حجز خدمة حقيقي ولا تسجيل لاعب فعلي ولا حجز ملعب ولا نتيجة مباراة رسمية؛ الأرقام تقديراتك أنت
ومفيش أي اتصال خارجي بيحصل من القالب ده.

التفاصيل في [docs/README.md](docs/README.md).
