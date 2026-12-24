# قالب تعليمي — Sahl Template: education

قالب تعليم: دروس بمواد ودقائق، جلسات مذاكرة وعدّاد تقدم محفوظ، واختبار قصير بنقاط وتقدير من درجة.

## البداية السريعة

```bash
# إنشاء مشروع جديد من القالب ده
python3 ../../sahlc.py new my-education --template education

# أو تشغيل القالب نفسه بالمفسر وبناء APK
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/education.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية والاختبار وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/lesson.sahl` ومنطق
  وحسابات نقية في `src/services/learning.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `sage` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

الدروس والأسئلة عينة محلية للعرض، مش منهج معتمد ولا شهادات. اربط محتوى تعليمي حقيقي وحسابات طلاب قبل النشر كمدرسة أو منصة.

التفاصيل في [docs/README.md](docs/README.md).
