# قالب مكتبتي — Sahl Template: library

قالب مكتبة: كتب بتتقدم صفحاتها، نسبة قراءة وصفحات متبقية، نقاط قراءة وخطة إنهاء بالأيام.

## البداية السريعة

```bash
# إنشاء مشروع جديد من القالب ده
python3 ../../sahlc.py new my-library --template library

# أو تشغيل القالب نفسه بالمفسر وبناء APK
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/library.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` بواجهة Material 3 هادية
  وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/book.sahl` ومنطق
  وحسابات نقية في `src/services/library.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

دي مش مكتبة رقمية ولا فيها نصوص كتب؛ العناوين والصفحات عينة محلية بعدّاد تقدم، ضيف كتبك وملفاتك بنفسك.

التفاصيل في [docs/README.md](docs/README.md).
