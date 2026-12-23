# أحجام إصدارات سهل — Release sizes

اتولد بـ`tools/build_release_examples.py`: بناء release لكل مثال في `dist/` بـR8 وتوقيع مفتاح اختبار للتدقيق (`build/audit-test-1.0.keystore` — مش مفتاح نشر). المخرجات في `dist/release/<Name>-release.apk` وتقرير JSON جنب كل واحد. التدقيق بـ`tools/audit_apks.py` (من غير aapt).

| التطبيق | المصدر | dist الحالي | release (R8) | التوفير | dex قبل R8 | dex بعد R8 | الحزمة | إصدار | صلاحيات |
|---|---|---|---|---|---|---|---|---|---|
| Masroufaty | `examples/expenses.sahl` | 201 KB | 145 KB | 28٪ | 458 KB | 133 KB | com.mostafa.sahlapp | 1.0.0 (10000) | 2 |
| Noor | `examples/ai-chat` | 489 KB | 753 KB | -54٪ | 471 KB | 181 KB | com.mostafa.noor | 1.1.0 (10100) | 3 |
| SahlBank | `examples/bank` | 225 KB | 181 KB | 20٪ | 471 KB | 147 KB | com.mostafa.bank | 1.0.0 (10000) | 3 |
| SahlBrowser | `examples/browser` | 229 KB | 201 KB | 12٪ | 466 KB | 164 KB | com.mostafa.sahlbrowser | 1.0.0 (10000) | 2 |
| SahlDevStudio | `examples/dev-studio` | 209 KB | 197 KB | 6٪ | 480 KB | 184 KB | com.mostafa.sahldev | 1.1.0 (10100) | 1 |
| SahlFiles | `examples/files` | 233 KB | 177 KB | 24٪ | 461 KB | 143 KB | com.mostafa.sahlfiles | 1.0.0 (10000) | 1 |
| SahlGame | `examples/game` | 237 KB | 181 KB | 24٪ | 461 KB | 141 KB | com.mostafa.sahlgame | 1.0.0 (10000) | 1 |
| SahlGame2 | `examples/game2` | 241 KB | 189 KB | 22٪ | 463 KB | 148 KB | com.mostafa.sahlgame2 | 1.0.0 (10000) | 1 |
| SahlMaps | `examples/maps-app` | 245 KB | 217 KB | 11٪ | 469 KB | 175 KB | com.mostafa.mapsapp | 1.0.0 (10000) | 5 |
| SahlMusic | `examples/music` | 245 KB | 177 KB | 28٪ | 464 KB | 140 KB | com.mostafa.music | 1.0.0 (10000) | 3 |
| SahlNotesPro | `examples/notes-pro` | 245 KB | 181 KB | 26٪ | 467 KB | 145 KB | com.mostafa.notespro | 1.0.0 (10000) | 2 |
| SahlPro | `examples/pro_app.sahl` | 217 KB | 141 KB | 35٪ | 453 KB | 128 KB | com.mostafa.sahlapp | 1.0.0 (10000) | 2 |
| SahlStore | `examples/store` | 241 KB | 173 KB | 28٪ | 462 KB | 137 KB | com.mostafa.sahlstore | 1.0.0 (10000) | 1 |
| SahlWeather | `examples/weather-app` | 241 KB | 189 KB | 22٪ | 469 KB | 156 KB | com.mostafa.weatherapp | 1.0.0 (10000) | 5 |
| Showcase | `examples/showcase` | 217 KB | 145 KB | 33٪ | 458 KB | 132 KB | com.mostafa.sahlshowcase | 1.0.0 (10000) | 0 |
| Yawmy | `examples/large-app` | 245 KB | 205 KB | 16٪ | 540 KB | 191 KB | com.mostafa.yawmy | 1.1.0 (10100) | 3 |

المجموع: dist ‏3957 KB -> release ‏3450 KB (تغير -13٪ مقابل dist الأقدم؛ أثر R8 نفسه في عمودي dex). كل release: minSdk 26، targetSdk 34، debuggable=false، موقّع ومتحقق منه بـapksigner، ومشاكل تدقيق: لا شيء.

ملحوظات صريحة:

- `SahlStudio.apk` مش في الجدول: مصدره Java يدوي (`studio-src/`) مش مشروع سهل، فمبيتبنيش بـ`sahlc release`؛ اتدقق بس (انظر `docs/release-audit.md`).
- الأمثلة المفردة (`expenses.sahl` و`pro_app.sahl`) بتاخد الحزمة الافتراضية `com.mostafa.sahlapp` في البناءين، فمينفعش يتثبتوا مع بعض على جهاز واحد؛ المشاريع بـ`sahl.json` ليها حزمها الخاصة.
- حجم dist الحالي مش دايماً من نفس كود اليوم (بعضه أقدم من موجات 1.0)، فالتوفير مقارنة تقريبية؛ عمودا dex قبل/بعد R8 من نفس البناء وهما المقارنة الدقيقة لأثر R8.
- مفتاح الاختبار للتدقيق المحلي بس؛ النشر الحقيقي بمفتاح المالك (`sahlc.py release --keystore ...`).
