# قالب شمسيتي — Sahl Template: solar

قالب طاقة شمسية: ألواح وبطاريات ومواعيد تنظيف ومتابعة تقديرية محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-solar --template solar
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/solar.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/solar_array.sahl` ومنطق
  وحسابات نقية في `src/services/solar.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر متابعة وحسابات محلي، مش شركة طاقة شمسية ولا تركيب ولا حساب إنتاج مضمون؛ الأسعار والأرقام
تقديراتك أنت وبتتحفظ على جهازك بس.

التفاصيل في [docs/README.md](docs/README.md).
