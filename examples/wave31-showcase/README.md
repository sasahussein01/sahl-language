# مولدات كسولة — wave31-showcase

تطبيق برهان موجة 31: تسلسل فيبوناتشي لا نهائي بمولد كسول
(`ولد`)، كل ضغطة زر بتسحب خمسة جداد من نفس المولد، وخط كسول
(تصفية زوجي + تربيع + `خد(5)`) من مصدر لا نهائي.

- الكود كله سهل: `src/services/generators.sahl` فيه المولدات،
  و`src/screens/home.sahl` بيسحب حتت صغيرة في الواجهة.
- بناء: `python3 sahlc.py all examples/wave31-showcase -o dist/SahlWave31.apk`
  (496,515 بايت، minSdk 26، target 34، صلاحية اهتزاز بس).
- التحقق: doctor/check/test + بناء وتدقيق APK وJVM مضيف في
  `tests/test_wave31_generators.py` — من غير محاكي ولا هاتف.
