# قالب بيتي — Sahl Template: home

قالب بيت: مهام صيانة وميزانية شهرية ونقاط إنجاز وأولويات حسب الاستحقاق.

## البداية السريعة

```bash
# إنشاء مشروع جديد من القالب ده
python3 ../../sahlc.py new my-home --template home

# أو تشغيل القالب نفسه بالمفسر وبناء APK
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/home.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` بواجهة Material 3 هادية
  وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/home_task.sahl` ومنطق
  وحسابات نقية في `src/services/home.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر مهام وميزانية يدوي، مش فني صيانة ولا دفع فواتير حقيقي؛ الشغل الخطر (كهربا وغاز) لفني متخصص.

التفاصيل في [docs/README.md](docs/README.md).
