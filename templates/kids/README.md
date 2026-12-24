# قالب صغاري — Sahl Template: kids

قالب أطفال وأبوة: أنشطة وقصص ونجوم تشجيع وهدف قراءة محفوظ محلياً.

## البداية السريعة

```bash
# إنشاء مشروع جديد من القالب ده
python3 ../../sahlc.py new my-kids --template kids

# أو تشغيل القالب نفسه بالمفسر وبناء APK
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/kids.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/activity.sahl` ومنطق
  وحسابات نقية في `src/services/kids.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر أنشطة وقراءة ونجوم محلي، مش بديل طبيب أطفال ولا رقابة أبوية ولا تتبع موقع؛ أي قرار صحي أو تربوي حساس مع مختص.

التفاصيل في [docs/README.md](docs/README.md).
