# قالب يومياتي — Sahl Template: journal

قالب يوميات: تدوينة يومية بمزاج محفوظة، متوسط مزاج ووصفه، نقاط استمرارية بسلسلة أيام، ورسالة يومية حسب المزاج.

## البداية السريعة

```bash
# إنشاء مشروع جديد من القالب ده
python3 ../../sahlc.py new my-journal --template journal

# أو تشغيل القالب نفسه بالمفسر وبناء APK
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/journal.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` بواجهة Material 3 هادية
  وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/entry.sahl` ومنطق
  وحسابات نقية في `src/services/journal.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

التدوينات محفوظة محلياً بعدّاد وآخر عنوان ومزاج، مش دفتر كامل قابل للتصفح ولا مزامنة ولا قفل ببصمة. وسّع التخزين لو محتاج أرشيفاً كاملاً.

التفاصيل في [docs/README.md](docs/README.md).
