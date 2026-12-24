# قالب تصويري — Sahl Template: photography

قالب تصوير: لقطات ومفضلة وحجم تخزين ونقاط إبداع وهدف تصوير أسبوعي.

## البداية السريعة

```bash
# إنشاء مشروع جديد من القالب ده
python3 ../../sahlc.py new my-photography --template photography

# أو تشغيل القالب نفسه بالمفسر وبناء APK
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/photography.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` بواجهة Material 3 هادية
  وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/photo.sahl` ومنطق
  وحسابات نقية في `src/services/photography.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر لقطات وأفكار، مش بيصور بنفسه ولا معرض صور حقيقي؛ صورك في معرض هاتفك وده بيسجل خططك ومفضلتك.

التفاصيل في [docs/README.md](docs/README.md).
