# مجلد البناء — يومي

المجلد ده مخرجات، مش مصدر:

- `preview.json` — بيانات المعاينة الحية (`python3 sahlc.py preview examples/large-app`).
- `reports/build-report.json` — تقرير آخر بناء (عدّ ووقت وحجم وصلاحيات وتكاملات).
- `sahl-app/` — ملفات وسيطة (Java مولّد وclasses وdex) أثناء بناء الـAPK.

الـAPK النهائي بيطلع في المكان اللي تختاره بـ `-o`، مثال `dist/Yawmy.apk`.
المجلد آمن للمسح في أي وقت؛ البناء الجاي هيعمله من جديد.
