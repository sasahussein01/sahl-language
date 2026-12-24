# قالب مهامي اليومية — Sahl Template: tasks

قالب مهام: إضافة مهمة بأولوية، إنجاز وعدّاد تقدم محفوظ، نقاط أولوية، وتصفية حسب الأولوية.

## البداية السريعة

```bash
# إنشاء مشروع جديد من القالب ده
python3 ../../sahlc.py new my-tasks --template tasks

# أو تشغيل القالب نفسه بالمفسر وبناء APK
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/tasks.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية والأولويات وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/task.sahl` ومنطق
  وحسابات نقية في `src/services/tasks.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

المهام محفوظة محلياً بعدّاد وآخر مهمة، مش قاعدة بيانات مهام كاملة ولا مزامنة بين أجهزة. وسّع النموذج والتخزين لو محتاج قوائم كاملة وتذكيرات.

التفاصيل في [docs/README.md](docs/README.md).
