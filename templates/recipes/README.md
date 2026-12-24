# قالب وصفاتي — Sahl Template: recipes

قالب وصفات: وصفات بمفضلة محفوظة، تحجيم مقادير حسب الحصص، سعرات الحصة، ومستوى صعوبة من الوقت والمكونات.

## البداية السريعة

```bash
# إنشاء مشروع جديد من القالب ده
python3 ../../sahlc.py new my-recipes --template recipes

# أو تشغيل القالب نفسه بالمفسر وبناء APK
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/recipes.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` بواجهة Material 3 هادية
  وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/recipe.sahl` ومنطق
  وحسابات نقية في `src/services/recipes.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

الوصفات أمثلة مدمجة والمفضلة عدّاد محلي، مش قاعدة وصفات كاملة ولا صور ولا مزامنة. وسّع النموذج والتخزين لو محتاج وصفاتك الخاصة كاملة.

التفاصيل في [docs/README.md](docs/README.md).
