# قالب حنّاتي — Sahl Template: henna

قالب نقش حنة: أقماع ومعجون وتصميمات ومواعيد محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-henna --template henna
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/henna.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/henna_design.sahl` ومنطق
  وحسابات نقية في `src/services/henna.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر متابعة وحسابات محلي، مش صالون حنة حقيقي ولا حجز نقش ولا ضمان ثبات لون؛ الأرقام تقديراتك أنت.

التفاصيل في [docs/README.md](docs/README.md).
