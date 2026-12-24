# wave33-showcase — release Maven + رد نداء SAM

تطبيق برهان موجة 33، مكتوب بسهل بس وشجرة كاملة:

- `dependencies` فيها Room + WorkManager، وبناء **release**
  بيربطهما فعلاً (AAR في dex/res/manifest + جسور
  `قاعدة_روم`/`عمل_وورك`) في APK موقّع معتّم بـR8، من الكاش
  الأوفلاين؛ التنزيل بس بـ`--fetch-deps` صراحة.
- رد نداء SAM: ترتيب `ArrayList` بمقارن سهل
  (`جافا_نادي(ق, "sort", [دالة(أ، ب) { ارجع أ - ب }])` —
  التحويل تلقائي)، و`رد_جافا("java.lang.Runnable", دالة)`
  صراحة، و`معلومات_رد_جافا` لفحص الواجهة.

## تحقق وبناء

```bash
python3 sahlc.py doctor examples/wave33-showcase
python3 sahlc.py check examples/wave33-showcase
SAHL_KEYSTORE_PASSWORD=... python3 sahlc.py release \
  examples/wave33-showcase -o dist/SahlWave33.apk --aab
python3 sahlc.py apk-audit --strict dist/SahlWave33.apk
```

برهان بناء وتدقيق وJVM مضيف، مش تشغيل هاتف (A72 غير متحقق
للموجة دي). كلمة سر keystore من البيئة بس.
