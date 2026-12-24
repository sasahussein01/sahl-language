# قالب رحلاتي — Sahl Template: travel

قالب سفر: وجهات وميزانية رحلة يومية، حاسبة تكلفة وتحويل عملة تقريبي، وقائمة تجهيزات محفوظة.

## البداية السريعة

```bash
# إنشاء مشروع جديد من القالب ده
python3 ../../sahlc.py new my-travel --template travel

# أو تشغيل القالب نفسه بالمفسر وبناء APK
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/travel.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية والتجهيزات وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/trip.sahl` ومنطق
  وحسابات نقية في `src/services/trips.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `ocean` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

الأسعار وسعر العملة عينة تقريبية للعرض وبتتغير، ومفيش حجز فعلي طيران أو فنادق. تحقق من الأسعار والمتطلبات من مصادر رسمية قبل أي حجز.

التفاصيل في [docs/README.md](docs/README.md).
