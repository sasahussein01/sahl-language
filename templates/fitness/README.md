# قالب نشاطي — Sahl Template: fitness

قالب نشاط: عدّاد خطوات يدوي محفوظ، رسم أسبوعي، نسبة هدف وسعرات مشي تقريبية، وتمارين وعدّاد مية.

## البداية السريعة

```bash
# إنشاء مشروع جديد من القالب ده
python3 ../../sahlc.py new my-fitness --template fitness

# أو تشغيل القالب نفسه بالمفسر وبناء APK
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/fitness.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية والتمارين وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/workout.sahl` ومنطق
  وحسابات نقية في `src/services/activity.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `ocean` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

العدّاد يدوي محلي ومش بيقرأ حساسات ولا بيانات صحية، والسعرات تقدير تقريبي. ده مش تتبع صحي طبي ومش بديل عن استشارة مختص.

التفاصيل في [docs/README.md](docs/README.md).
