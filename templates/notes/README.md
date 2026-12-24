# قالب ملاحظاتي — Sahl Template: notes

قالب ملاحظات: كتابة وحفظ ملاحظة محلياً بوسوم، بحث، عد كلمات وملخص قصير، وقائمة ملاحظات عينة.

## البداية السريعة

```bash
# إنشاء مشروع جديد من القالب ده
python3 ../../sahlc.py new my-notes --template notes

# أو تشغيل القالب نفسه بالمفسر وبناء APK
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/notes.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وكل الملاحظات وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/note.sahl` ومنطق
  وحسابات نقية في `src/services/notes.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `sand` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

الحفظ محلي على الجهاز بس، مش مزامنة سحابية ومفيش نسخ احتياطي تلقائي. لو عايز مزامنة اربط خدمة حقيقية مع تشفير وحسابات مستخدمين.

التفاصيل في [docs/README.md](docs/README.md).
