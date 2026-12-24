# قالب تكييفي — Sahl Template: cooling

قالب تكييف: وحدات وفلاتر ومواعيد تنظيف وصيانة محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-cooling --template cooling
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/cooling.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/cooling_unit.sahl` ومنطق
  وحسابات نقية في `src/services/cooling.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر متابعة وحسابات محلي، مش فني تكييف حقيقي ولا تشخيص عطل ولا شحن فريون؛ الأسعار والأرقام
تقديراتك أنت وبتتحفظ على جهازك بس.

التفاصيل في [docs/README.md](docs/README.md).
