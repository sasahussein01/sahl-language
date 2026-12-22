# برهان لوتي — Lottie proof

مثال إثبات ربط تبعيات Maven/AAR الحقيقي في سهل: مكتبة
`com.airbnb.android:lottie:6.5.2` معلنة في `sahl.json`، بتتنزل
من Maven Central (وتبعياتها المتعدية زي AppCompat من Google
Maven) للكاش الأوفلاين، بصماتها بتتقفل في `sahl.lock.json`،
ووقت بناء الـAPK بتتربط فعلاً: `classes.jar` في الـdex، وموارد
الـAAR بـaapt2، ومانيفست المكتبات بيندمج. مكوّن `متحرك "success"`
بيشغل `assets/lottie/success.json` بمكتبة Lottie نفسها.

```bash
# تنزيل صريح (مرة واحدة، بيستخدم شبكة) + قفل البصمات
python3 sahlc.py deps examples/lottie-proof --fetch
# بناء من الكاش (أوفلاين، من غير شبكة)
python3 sahlc.py build examples/lottie-proof -o LottieProof.apk
```

البناء من غير `--fetch` الأول هيفشل برسالة واضحة لو الكاش فاضي —
سهل مبينزلش حاجة لوحده أبداً عشان حصة النت.
