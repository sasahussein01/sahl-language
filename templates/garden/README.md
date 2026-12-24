# قالب حديقتي — Sahl Template: garden

قالب حديقة: نباتات وري محسوب بالماء ونقاط عناية وموعد الري الجاي.

## البداية السريعة

```bash
# إنشاء مشروع جديد من القالب ده
python3 ../../sahlc.py new my-garden --template garden

# أو تشغيل القالب نفسه بالمفسر وبناء APK
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/garden.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` بواجهة Material 3 هادية
  وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/plant.sahl` ومنطق
  وحسابات نقية في `src/services/garden.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر ري وعناية يدوي، مش حساس رطوبة ولا ري تلقائي ولا تشخيص أمراض نبات؛ شوف التربة بنفسك قبل ما تسقي.

التفاصيل في [docs/README.md](docs/README.md).
