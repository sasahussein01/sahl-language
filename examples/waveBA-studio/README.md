# استوديو موجة BA — Sahl Wave BA Studio

تطبيق إثبات بسهل بس لستة عشر قالب مرافق مجتمعية ومهن يومية
(تخطيط وحسابات محلية) جديدة:
`railwaystation` محطتي،
`postoffice` بريدي،
`recycling` تدويري،
`composting` سمادي،
`seedbank` بذرتي،
`fishfarm` سمكي،
`poultry` دواجني،
`coldstore` ثلاجتي،
`shipyard` ترسانتي،
`brickkiln` قميني،
`roadworks` طرقي،
`parkcare` منتزهي،
`zoocare` جنينتي،
`horsestable` اسطبلي،
`boxinggym` ملاكمي،
`laboratory` معملي.

## تشغيل وبناء

```bash
python3 ../../sahlc.py doctor .
python3 ../../sahlc.py check .
python3 ../../sahlc.py run .
python3 ../../sahlc.py build . -o build/waveBA.apk
```

تسع صفحات (رئيسية + ثماني صفحات مجالات زوجية)، حسابات نقية
بنفس صيغ أول حساب في كل قالب، وخط Noto Sans Arabic حقيقي
وصورة وLottie حقيقيين في `assets/`، واختبارات منطق ودخان.
حدود صريحة: دفتر تخطيط وحسابات محلي،
مش تنفيذ فعلي من التطبيق ولا اتصال بخدمة خارجية ولا تنفيذ خدمة فعلي.
التحقق مفسر وفحص دلالي وdoctor وبناء APK وتدقيقه؛ التشغيل
على Galaxy A72 لسه تجربة صاحبه، ومفيش ادعاء عكس كده.
