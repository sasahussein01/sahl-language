# مولدات غير متزامنة — wave34-showcase

تطبيق برهان موجة 34: تدفق نبضات لا نهائي بمولد غير متزامن
(`غير_متزامن دالة` + `ولد` + `نام`)، كل ضغطة زر بتسحب خمسة
جداد بخطوات قابلة للانتظار من غير ما الواجهة تقف، وخط كسول
(تصفية زوجي + تربيع برد نداء غير متزامن + `خد(5)`).

- الكود كله سهل: `src/services/async_generators.sahl` فيه
  المولدات، و`src/screens/home.sahl` بيسحب في مهمة `اطلق`.
- بناء: `python3 sahlc.py all examples/wave34-showcase -o dist/SahlWave34.apk`
  (504,707 بايت، minSdk 26، target 34، صلاحية اهتزاز بس).
- التحقق: doctor/check/test/fmt + بناء وتدقيق APK وJVM مضيف
  في `tests/test_wave34_async_generators.py` — من غير محاكي
  ولا هاتف.
