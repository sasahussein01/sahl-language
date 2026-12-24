# قالب منحلي — Sahl Template: beekeeping

قالب نحل: براويز خلايا وعسل موسم وسكر تغذية وشمع محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-beekeeping --template beekeeping
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/beekeeping.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/hive_record.sahl` ومنطق
  وحسابات نقية في `src/services/beekeeping.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر متابعة وحسابات محلي، مش إرشاد تربية نحل رسمي ولا بيع عسل ولا تشخيص مرض خلية؛ الأسعار والأرقام
تقديراتك أنت وبتتحفظ على جهازك بس.

التفاصيل في [docs/README.md](docs/README.md).
