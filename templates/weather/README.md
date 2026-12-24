# قالب طقسي — Sahl Template: weather

قالب طقس: مدن بحرارة وحالة عينة، رسم حرارة ساعات، تحويل مئوية لفهرنهايت ونصيحة لبس حسب الحرارة.

## البداية السريعة

```bash
# إنشاء مشروع جديد من القالب ده
python3 ../../sahlc.py new my-weather --template weather

# أو تشغيل القالب نفسه بالمفسر وبناء APK
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/weather.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية والأسبوع وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/city.sahl` ومنطق
  وحسابات نقية في `src/services/weather.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `ocean` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

الأرقام اللي في القالب عينة عرض ثابتة، مش طقس حي. اربط خدمة طقس حقيقية بمفتاحك واعرض وقت التحديث والمصدر قبل النشر.

التفاصيل في [docs/README.md](docs/README.md).
