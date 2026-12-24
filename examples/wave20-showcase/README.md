# برهان موجة 20 — مكتبات سهل

Room + WorkManager مربوطة من Google Maven بإعدادات
`deps --preset room` و`--preset workmanager`، وتداخل جافا
مكتوب النوع (`جافا_حقل/ثابت_مكتوب/انشئ/نادي/كتالوج_جافا`)
على كلاسات المكتبة نفسها — من سهل بس.

البناء: `python3 sahlc.py deps examples/wave20-showcase --fetch`
مرة (تنزيل صريح)، بعدين
`python3 sahlc.py build examples/wave20-showcase -o dist/SahlWave20.apk`.
الناتج المقاس: 2,993,554 بايت، 39 مكتبة مربوطة (7.73MB
AAR/JAR قبل الضغط). برهان بناء/dex، مش تشغيل هاتف.
التفاصيل: `docs/libs-wave20.md`.
