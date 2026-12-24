# قالب حيواني — Sahl Template: pets

قالب حيوانات أليفة: وجبات ومشي ونقاط رعاية وهدف نشاط يومي.

## البداية السريعة

```bash
# إنشاء مشروع جديد من القالب ده
python3 ../../sahlc.py new my-pets --template pets

# أو تشغيل القالب نفسه بالمفسر وبناء APK
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/pets.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` بواجهة Material 3 هادية
  وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/pet.sahl` ومنطق
  وحسابات نقية في `src/services/pets.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر رعاية ومواعيد يدوي، مش بديل طبيب بيطري ولا تشخيص ولا جرعات دوا؛ أي تعب أو تطعيم اسأل بيطري.

التفاصيل في [docs/README.md](docs/README.md).
