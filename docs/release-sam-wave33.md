# ربط Maven في release + رد نداء SAM — موجة 33

## release بيربط التبعيات

قبل الموجة دي `release` كان بيهمل `dependencies` ويرفض جسور
AndroidX/Gecko برسالة «ابنِ بالبناء العادي». دلوقتي نفس ربط
`build` بالظبط شغال في الإصدار الموقّع:

```bash
SAHL_KEYSTORE_PASSWORD=... python3 sahlc.py release myapp \
  -o app-release.apk --aab            # كاش أوفلاين (الافتراضي)
SAHL_KEYSTORE_PASSWORD=... python3 sahlc.py release myapp \
  -o app-release.apk --fetch-deps     # تنزيل صريح من Maven
```

- حل التبعيات (+المتعدية) من الكاش والقفل، وفك AAR:
  `classes.jar`/`libs/*.jar` في dex (متعدد لو لزم)، و`res`
  بتتجمّع وتتربط بـ`--extra-packages` (R.java لكل حزمة
  مكتبة)، ومانيفست المكتبات بيندمج (صلاحيات/مكونات/
  meta-data)، و`assets`/`jni` (مع `abiFilters`) بيتحزموا،
  و`zipalign -p` لما فيه `.so`.
- جسور Lottie (`متحرك`) وGeckoView (`متصفح_جيكو`) وAndroidX
  (CameraX/Media3/Room/WorkManager) بتُزرع في release زي
  build، وغياب تبعية جسر = خطأ عربي بالإحداثيات قبل javac.
- R8: حزم المكتبات وحزمة الجسور `com.sahl.deps` بتفضل
  بأسمائها (`-keep`) عشان مكونات مانيفست المكتبة وانعكاسها
  الداخلي، مع `-dontwarn` لتبعياتها الاختيارية غير
  المربوطة (Room→paging مثلاً) بدل فشل R8 كله. التطبيق
  وruntime بيتعتموا عادي وmapping بيطلع جنب الـAPK.
  قواعد consumer-rules بتاعة الـAAR نفسها مش بتتقرا (حد
  صريح) — الاحتفاظ بالحزمة هو البديل الآمن.
- AAB: موارد المكتبات بتتربط proto بنفس الطريقة، وأصول
  المكتبات و`.so` بيروحوا وحدة base.
- التقرير (`*-release-report.json`) والـprovenance بقى
  فيهم `dependencies`/`deps_total_bytes`/`abi_filters`/
  `dex_files`. كلمة سر keystore من البيئة بس زي ما هي.

## رد نداء SAM (callback)

دالة سهل بتتحول واجهة جافا بدالة مجردة واحدة (SAM) بـ
`java.lang.reflect.Proxy` حقيقي:

```sahl
# تلقائي: دالة مكان معامل واجهة SAM
متغير ق = جافا_انشئ("java.util.ArrayList", [])
جافا_نادي(ق, "add", [3])
جافا_نادي(ق, "add", [1])
جافا_نادي(ق, "sort", [دالة(أ, ب) { ارجع أ - ب }])   # Comparator

# صريح: مقبض واجهة يعدي لأي نداء/حقل
متغير مهمة = رد_جافا("java.lang.Runnable", دالة() { اهتز(30) })
جافا_نادي(مهمة, "run", [])
اطبع جافا_نوع(مهمة)                    # java.lang.Runnable
اطبع جافا_هل_من(مهمة, "java.lang.Runnable")   # صح

# فحص واجهة قبل الاستخدام
متغير ع = معلومات_رد_جافا("java.util.Comparator")
اطبع ع["هل_سام"] + " " + ع["دالة"]     # صح compare
```

- التحويل التلقائي شغال في النداءات (استنتاج ومكتوبة)
  والمنشئات وتعيين الحقول (`جافا_عين_حقل`) لما نوع المعامل/
  الحقل واجهة SAM؛ والراجع من دالة سهل بيتحول لنوع راجع
  الدالة المجردة (رقم→`int`، قائمة→مصفوفة، دالة→SAM...).
- وسائط النداء بتتحول لقيم سهل بنفس قواعد `SahlJava`
  (أرقام/نص/قوائم/قاموس/مقبض معتم)، واستثناء دالة سهل
  بيعدي زي ما هو، و`equals`/`hashCode`/`toString` بهوية
  المقبض.
- حدود صريحة: واجهات SAM بس (دالة مجردة واحدة؛ دوال
  `Object` مش بتتحسب) — واجهة متعددة الدوال أو صنف مش
  واجهة = خطأ عربي. راجع «لا» لدالة بدائية الراجع = خطأ
  عربي. المفسر بيتحقق من الاسم والدالة ويرجع مقبض
  `__java_callback__` و`معلومات_رد_جافا` بترجع
  `غير_متاح_في_المفسر` (مفيش JVM جواه) — التنفيذ في APK.
  الرد بيتنفذ على خيط المنادي (مكتبة ممكن تنادي من خيط
  خلفي؛ لمس الواجهة مسؤوليتك زي Java بالظبط).

## برهان

`examples/wave33-showcase`: Room + WorkManager مربوطة في
بناء release موقّع معتّم + ترتيب بمقارن سهل و`Runnable`
صريح. `dist/SahlWave33.apk` + `dist/SahlWave33.aab`
(bundletool validate ok) و`apk-audit --strict`، وJVM مضيف
لـSAM في `tests/test_wave33_release_sam.py`. برهان بناء
وتدقيق، مش تشغيل هاتف A72 ولا محاكي في الموجة دي.
المولدات غير المتزامنة لسه مؤجلة بصراحة.
