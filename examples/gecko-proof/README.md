# برهان جيكو — GeckoView proof

مثال إثبات ربط GeckoView (محرك فايرفوكس، MPL-2.0) الحقيقي في سهل:
`org.mozilla.geckoview:geckoview-arm64-v8a:162.0.20261218144139`
من `https://maven.mozilla.org/maven2` (+ تبعياته المتعدية من
Google Maven / Maven Central)، مع `"abiFilters": ["arm64-v8a"]`.
مكوّن `متصفح_جيكو("https://example.com")` بيولد جسر
`com.sahl.deps.SahlGecko` (GeckoRuntime + GeckoSession + GeckoView)
وقت البناء وبيفتح الرابط؛ `حدث_جيكو`/`رجوع_جيكو`/`تقدم_جيكو`/
`افتح_في_جيكو` بيشتغلوا على نفس الجلسة.

```bash
# تنزيل صريح مرة واحدة (AAR 89.66MB، الحل الكلي 54 مكتبة/104.99MB)
# محتاج كمان r8.jar حديث في .toolchain (d8 بتاع build-tools 34
# بيقع NPE على classfiles GeckoView 162 — شوف docs/dependencies.md)
python3 sahlc.py deps examples/gecko-proof --fetch
# بناء من الكاش أوفلاين (الـAPK بيقعد في build المثال، مش dist)
python3 sahlc.py build examples/gecko-proof -o examples/gecko-proof/build/GeckoProof.apk
```

تحذير حجم صريح: الـAPK الناتج اتقاس 99,026,519 بايت (94.4MiB،
dexين + 15 ملف `.so` arm64 منهم `libxul.so`، وapksigner verify
عدى) وبيقعد في `build/` المثال بس، مش `dist`. ده برهان ربط
وبناء، مش تطبيق للنشر على حصة محدودة ولا متجرب على جهاز — المتصفح
الخفيف الافتراضي في سهل هو `متصفح` (WebView مدمج من غير زيادة).
استخدام `متصفح_جيكو` من غير التبعية في `sahl.json` بيوقف البناء
برسالة عربية واضحة بدل خطأ javac.

## wave5 — متخفي + WebExtension + سطح مكتب + بروكسي

المثال فيه كمان: `متصفح_جيكو_متخفي` (جلسة `usePrivateMode`
بعزل حقيقي للكوكيز والتخزين)، وزر «ثبت uBlock Origin» بينده
`ثبت_اضافة_جيكو(م)` اللي بيستخدم
`GeckoRuntime.getWebExtensionController().install(url)` على
xpi موقّع من AMO (`addons.mozilla.org/firefox/downloads/latest/ublock-origin/latest.xpi`)
بموافقة صلاحيات على المطلوب بس ومن غير تصفح متخفي، وزر قائمة
الإضافات، ووضع سطح مكتب (`USER_AGENT_MODE_DESKTOP`)، وبروكسي
جيكو بملف إعدادات `network.proxy.*` (بيتطبق عند إنشاء المحرك،
ولو شغال فمن التشغيل الجاي — والبروكسي مش VPN).

ده برهان تجميع وبناء: الجسر بيعدي javac/d8 ضد GeckoView 162
الحقيقي والـAPK بيقعد في `build/` المثال بس مش `dist`. تثبيت
uBlock فعلياً على جهاز وتشغيله لسه مش متجرب هنا. التفاصيل
والحدود: `../../docs/browser.md`.
