# أحجام إصدارات سهل — Release sizes

اتولد بـ`tools/build_release_examples.py`: بناء release لكل مثال في `dist/` بـR8 وتوقيع مفتاح اختبار للتدقيق (`build/sahl-audit-test.keystore` — مش مفتاح نشر). المخرجات في `dist/release/<Name>-release.apk` وتقرير JSON جنب كل واحد. التدقيق بـ`tools/audit_apks.py` (من غير aapt).

| التطبيق | المصدر | dist الحالي | release (R8) | التوفير | dex قبل R8 | dex بعد R8 | الحزمة | إصدار | صلاحيات |
|---|---|---|---|---|---|---|---|---|---|
| Masroufaty | `examples/expenses.sahl` | 221 KB | 77 KB | 65٪ | 463 KB | 138 KB | com.mostafa.sahlapp | 1.0.0 (10000) | 2 |
| Noor | `examples/ai-chat` | 505 KB | 381 KB | 25٪ | 476 KB | 185 KB | com.mostafa.noor | 1.1.0 (10100) | 3 |
| SahlBank | `examples/bank` | 245 KB | 105 KB | 57٪ | 480 KB | 154 KB | com.mostafa.bank | 1.0.0 (10000) | 3 |
| SahlBrowser | `examples/browser` | 245 KB | 117 KB | 52٪ | 471 KB | 169 KB | com.mostafa.sahlbrowser | 1.0.0 (10000) | 2 |
| SahlDevStudio | `examples/dev-studio` | 225 KB | 101 KB | 55٪ | 485 KB | 189 KB | com.mostafa.sahldev | 1.1.0 (10100) | 1 |
| SahlFiles | `examples/files` | 245 KB | 105 KB | 57٪ | 468 KB | 148 KB | com.mostafa.sahlfiles | 1.0.0 (10000) | 1 |
| SahlGame | `examples/game` | 249 KB | 109 KB | 56٪ | 467 KB | 146 KB | com.mostafa.sahlgame | 1.0.0 (10000) | 1 |
| SahlGame2 | `examples/game2` | 253 KB | 117 KB | 54٪ | 470 KB | 153 KB | com.mostafa.sahlgame2 | 1.0.0 (10000) | 1 |
| SahlMaps | `examples/maps-app` | 257 KB | 129 KB | 50٪ | 476 KB | 180 KB | com.mostafa.mapsapp | 1.0.0 (10000) | 5 |
| SahlMusic | `examples/music` | 245 KB | 105 KB | 57٪ | 471 KB | 145 KB | com.mostafa.music | 1.0.0 (10000) | 3 |
| SahlNotesPro | `examples/notes-pro` | 249 KB | 105 KB | 58٪ | 473 KB | 149 KB | com.mostafa.notespro | 1.0.0 (10000) | 2 |
| SahlPro | `examples/pro_app.sahl` | 217 KB | 77 KB | 65٪ | 458 KB | 132 KB | com.mostafa.sahlapp | 1.0.0 (10000) | 2 |
| SahlStore | `examples/store` | 245 KB | 105 KB | 57٪ | 469 KB | 143 KB | com.mostafa.sahlstore | 1.0.0 (10000) | 1 |
| SahlWeather | `examples/weather-app` | 245 KB | 109 KB | 56٪ | 474 KB | 160 KB | com.mostafa.weatherapp | 1.0.0 (10000) | 5 |
| Showcase | `examples/showcase` | 221 KB | 77 KB | 65٪ | 464 KB | 137 KB | com.mostafa.sahlshowcase | 1.0.0 (10000) | 0 |
| Yawmy | `examples/large-app` | 249 KB | 101 KB | 60٪ | 552 KB | 200 KB | com.mostafa.yawmy | 1.1.0 (10100) | 3 |

المجموع: dist ‏4113 KB -> release ‏1918 KB (تغير -53٪؛ البناءان من نفس كود 1.0.0 في إعادة بناء موحدة موجة 9). كل release: minSdk 26، targetSdk 34، debuggable=false، موقّع ومتحقق منه بـapksigner، ومشاكل تدقيق: لا شيء.

ملحوظات صريحة:

- `SahlStudio.apk` مش في الجدول: مصدره Java يدوي (`studio-src/`) مش مشروع سهل، فمبيتبنيش بـ`sahlc release`؛ اتدقق بس (انظر `docs/release-audit.md`).
- الأمثلة المفردة (`expenses.sahl` و`pro_app.sahl`) بتاخد الحزمة الافتراضية `com.mostafa.sahlapp` في البناءين، فمينفعش يتثبتوا مع بعض على جهاز واحد؛ المشاريع بـ`sahl.json` ليها حزمها الخاصة.
- dist وrelease اتبنوا في إعادة بناء موحدة واحدة من نفس كود 1.0.0 (بعد إصلاح موسيقى سهل): dist بأداة `tools/build_dist_examples.py` وتوقيع debug، وrelease هنا بـR8 وتوقيع مفتاح اختبار التدقيق الواحد.
- مفتاح اختبار التدقيق الواحد لكل release: `build/sahl-audit-test.keystore`، alias `sahl-audit-test`، كلمة سره موثقة علناً (`sahl-audit-test`) لأنها مش سر — للتدقيق المحلي بس ومش للنشر أبداً؛ النشر الحقيقي بمفتاح المالك الخاص (`sahlc.py release --keystore ...` وكلمته من البيئة بس).
