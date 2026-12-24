# قالب عيادتي — Sahl Template: clinic

قالب عيادة: حجز موعد محلي بتخصص، وصف انتظار، رسوم كشف تقريبية، ونسبة حضور ونقاط التزام.

## البداية السريعة

```bash
# إنشاء مشروع جديد من القالب ده
python3 ../../sahlc.py new my-clinic --template clinic

# أو تشغيل القالب نفسه بالمفسر وبناء APK
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/clinic.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` بواجهة Material 3 هادية
  وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/appointment.sahl` ومنطق
  وحسابات نقية في `src/services/clinic.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده مش حجز طبي حقيقي ولا بيتواصل مع أي عيادة؛ المواعيد والرسوم عينة محلية على الجهاز، أكّد حجزك مع العيادة نفسها قبل ما تروح.

التفاصيل في [docs/README.md](docs/README.md).
