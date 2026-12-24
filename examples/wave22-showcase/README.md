# wave22-showcase

تطبيق أندرويد مكتوب بلغة سهل (أمان وإصدار موجة 22).

## تشغيل وبناء
- تشغيل بالمفسر: `python3 sahlc.py run .`
- فحص دلالي: `python3 sahlc.py check .`
- معاينة حية (بيانات): `python3 sahlc.py preview .`
- بناء APK: `python3 sahlc.py build . -o app.apk`
- هيكل المشروع: `python3 sahlc.py tree .`

الإعدادات في `sahl.json` (الاسم، الحزمة، السمة، الصلاحيات، hot_reload).
نقطة الدخول `src/main.sahl` وبتستورد الشاشات والمكونات من `src/`.
