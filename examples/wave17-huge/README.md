# wave17-huge

تطبيق أندرويد ضخم مكتوب بلغة سهل بس، اتولد بـ
`python3 sahlc.py agent scaffold` (26 ميزة،
30 صفحة).

## أوامر الوكيل
- خطة من غير كتابة: `python3 sahlc.py agent plan wave17-huge --json`
- تحقق (doctor + check + test): `python3 sahlc.py agent verify . --json`
- بناء + اختبار: `python3 sahlc.py agent pipeline . -o app.apk --json`
- بناء + لقطة من المحاكي/الجهاز:
  `python3 sahlc.py agent pipeline . -o app.apk --screenshot build/screen.png --json`
- لقطة بس: `python3 sahlc.py screenshot -o build/screen.png --json`
- أدوات الوكيل (مانيفست): `python3 sahlc.py agent tools --json`

اللقطة محتاجة محاكي/جهاز متصل بـ adb؛ من غيره الأمر بيفشل برسالة
واضحة ومبيعملش صورة وهمية.
