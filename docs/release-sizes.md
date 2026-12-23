# أحجام إصدارات سهل — Release sizes

اتولد بـ`tools/build_release_examples.py`: بناء release لكل مثال في `dist/` بـR8 وتوقيع مفتاح اختبار للتدقيق (`build/audit-test.keystore` — مش مفتاح نشر). المخرجات في `dist/release/<Name>-release.apk` وتقرير JSON جنب كل واحد. التدقيق بـ`tools/audit_apks.py` (من غير aapt).

| التطبيق | المصدر | dist الحالي | release (R8) | التوفير | dex قبل R8 | dex بعد R8 | الحزمة | إصدار | صلاحيات |
|---|---|---|---|---|---|---|---|---|---|
| Masroufaty | `examples/expenses.sahl` | 68 KB | 108 KB | -58٪ | 282 KB | 99 KB | com.mostafa.sahlapp | 1.0.0 (10000) | 2 |
| Noor | `examples/ai-chat` | 713 KB | 725 KB | -2٪ | 328 KB | 152 KB | com.mostafa.noor | 1.1.0 (10100) | 3 |
| SahlBank | `examples/bank` | 149 KB | 141 KB | 5٪ | 323 KB | 110 KB | com.mostafa.bank | 1.0.0 (10000) | 3 |
| SahlBrowser | `examples/browser` | 189 KB | 165 KB | 13٪ | 323 KB | 129 KB | com.mostafa.sahlbrowser | 1.0.0 (10000) | 2 |
| SahlDevStudio | `examples/dev-studio` | 116 KB | 132 KB | -14٪ | 328 KB | 120 KB | com.mostafa.sahldev | 1.0.0 (10000) | 1 |
| SahlFiles | `examples/files` | 189 KB | 137 KB | 28٪ | 315 KB | 104 KB | com.mostafa.sahlfiles | 1.0.0 (10000) | 1 |
| SahlGame | `examples/game` | 193 KB | 141 KB | 27٪ | 315 KB | 102 KB | com.mostafa.sahlgame | 1.0.0 (10000) | 1 |
| SahlMaps | `examples/maps-app` | 157 KB | 173 KB | -10٪ | 321 KB | 130 KB | com.mostafa.mapsapp | 1.0.0 (10000) | 3 |
| SahlMusic | `examples/music` | 149 KB | 137 KB | 8٪ | 319 KB | 104 KB | com.mostafa.music | 1.0.0 (10000) | 2 |
| SahlPro | `examples/pro_app.sahl` | 60 KB | 104 KB | -73٪ | 310 KB | 93 KB | com.mostafa.sahlapp | 1.0.0 (10000) | 2 |
| SahlStore | `examples/store` | 189 KB | 137 KB | 28٪ | 317 KB | 101 KB | com.mostafa.sahlstore | 1.0.0 (10000) | 1 |
| Showcase | `examples/showcase` | 177 KB | 109 KB | 38٪ | 314 KB | 97 KB | com.mostafa.sahlshowcase | 1.0.0 (10000) | 0 |
| Yawmy | `examples/large-app` | 260 KB | 160 KB | 38٪ | 390 KB | 150 KB | com.mostafa.yawmy | 1.1.0 (10100) | 3 |

المجموع: dist ‏2609 KB -> release ‏2369 KB (تغير -9٪ مقابل dist الأقدم؛ أثر R8 نفسه في عمودي dex). كل release: minSdk 26، targetSdk 34، debuggable=false، موقّع ومتحقق منه بـapksigner، ومشاكل تدقيق: لا شيء.

ملحوظات صريحة:

- `SahlStudio.apk` مش في الجدول: مصدره Java يدوي (`studio-src/`) مش مشروع سهل، فمبيتبنيش بـ`sahlc release`؛ اتدقق بس (انظر `docs/release-audit.md`).
- الأمثلة المفردة (`expenses.sahl` و`pro_app.sahl`) بتاخد الحزمة الافتراضية `com.mostafa.sahlapp` في البناءين، فمينفعش يتثبتوا مع بعض على جهاز واحد؛ المشاريع بـ`sahl.json` ليها حزمها الخاصة.
- حجم dist الحالي مش دايماً من نفس كود اليوم (بعضه أقدم من موجات 1.0)، فالتوفير مقارنة تقريبية؛ عمودا dex قبل/بعد R8 من نفس البناء وهما المقارنة الدقيقة لأثر R8.
- مفتاح الاختبار للتدقيق المحلي بس؛ النشر الحقيقي بمفتاح المالك (`sahlc.py release --keystore ...`).
