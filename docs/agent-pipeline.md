# خط الوكلاء — مشروع ضخم + بناء + اختبار + لقطة من جوه التطبيق

أدوات wave13 (Task D) في `sahl_lang/agent_tools.py`: أي وكيل ذكاء
اصطناعي يقدر يخطط مشروع سهل ضخم، يولّده متعدد الملفات، يتحقق منه،
يبني APK، يشغل اختباراته، ويصور من جوه التطبيق على محاكي/جهاز —
بأوامر واحدة ومخرجات `--json` قابلة للقراءة الآلية.

## الأوامر بالظبط

```bash
# 1) خطة من غير كتابة أي ملف (ميزات/صفحات/مكونات/أصول/تبعيات/شجرة)
python3 sahlc.py agent plan myapp --preset huge --json
python3 sahlc.py agent plan myapp --features store,cart,chat \
    --pages reports,admin_panel --components price_tag \
    --assets images/hero.png,fonts/kufi.ttf --deps lottie --json

# 2) توليد المشروع الضخم (شجرة كاملة، سهل بس)
python3 sahlc.py agent scaffold myapp --preset commerce --json
python3 sahlc.py scaffold myapp --preset huge --json        # اسم مختصر
python3 sahlc.py agent scaffold myapp --features tasks,notes,expenses \
    --pages reports --components price_tag --deps room --json

# 3) تحقق واحد: doctor + check + test (و--lint اختياري)
python3 sahlc.py agent verify myapp --json

# 4) الخط الكامل: verify + build APK (+ اختبار قبل البناء)
python3 sahlc.py agent pipeline myapp -o app.apk --json

# 5) الخط الكامل + لقطة حقيقية من جوه التطبيق على محاكي/جهاز adb
#    (بيثبت الـAPK، يفتحه، يستنى --wait ثواني، وبعدين يصور)
python3 sahlc.py agent pipeline myapp -o app.apk \
    --screenshot build/screen.png --json
python3 sahlc.py agent pipeline myapp -o app.apk \
    --screenshot build/screen.png --serial emulator-5554 --wait 5 --json

# 6) لقطة بس من الشاشة الحالية للجهاز/المحاكي
python3 sahlc.py screenshot -o build/screen.png --json
python3 sahlc.py agent screenshot -o build/screen.png --timeout 60 --json

# 7) مانيفست أدوات الوكلاء (اكتشاف شبيه بـMCP: أسماء + مخططات إدخال)
python3 sahlc.py agent tools --json
python3 sahlc.py agent tools --write        # يكتب tools/agent-tools.json
```

كل أمر بيقبل `--json` وبيطلع تقريراً واحداً فيه `ok` وخطوات
(`steps`) وأسباب فشل مصنّفة، وكود الخروج 0 للنجاح و1 للفشل — الوكيل
يقرأ JSON ويتصرف، مش بيخمّن من نص بشري.

## الـpresets والميزات

| preset | الميزات |
|---|---|
| `minimal` | نواة بس (رئيسية + إعدادات) |
| `standard` (افتراضي) | search, favorites, notifications, profile |
| `productivity` | tasks, notes, expenses, charts, notifications, search |
| `commerce` | store, cart, checkout, orders, favorites, search, profile, notifications |
| `social` | onboarding, auth, profile, chat, ai, notifications, search, media |
| `media` | media, music, camera, files, browser, favorites |
| `huge` / `all` | كل الـ26 ميزة |

الميزات الـ26: onboarding, auth, profile, search, favorites,
notifications, store, cart, checkout, orders, chat, ai, browser, maps,
camera, media, music, files, charts, tasks, notes, expenses, weather,
game, database, help. `--features` بتتدمج مع `--preset` لو الاتنين
اتكتبوا. ميزة/preset/صفحة/تبعية مش معروفة = خطأ عربي واضح بقائمة
المتاح، مش تخمين.

## شكل المشروع المولّد

```text
myapp/
  sahl.json            # + قسم agent: الميزات والصفحات والتبعيات المقترحة
  AGENTS.md  README.md  .github/workflows/build.yml
  src/main.sahl        # كتلة تطبيق وحيدة + صفحات + شريط سفلي (5 بالكتير)
  src/state.sahl  src/themes/theme.sahl
  src/screens/         # home + settings + صفحات --pages
  src/components/      # header/empty_state/stat_card/action_row + --components
  src/services/        # storage / api / analytics
  src/models/          # item / user
  src/utils/           # format / validate (نقية، مختبرة)
  src/features/<slug>/ # screen.sahl + component.sahl + service.sahl + model.sahl
  assets/{images,icons,fonts,lottie,data}/   # data/<slug>.json لكل ميزة
  tests/test_core.sahl + tests/test_<slug>.sahl لكل ميزة
  docs/{architecture,features}.md  config/features.json  design/tokens.json
```

- `preset huge` = 193 ملفاً (147 سهل)، 28 صفحة، 27 اختباراً — وكلها
  بتعدي `agent verify` (doctor + check + test) من أول مرة.
- الشريط السفلي 5 عناصر بالكتير مهما كبر المشروع؛ باقي الصفحات
  بتتفتح من قائمة الرئيسية — النمو في العمق، مش تكديس على الشاشة.
- خدمة كل ميزة منطق نقي (`ملخص_<slug>`/`عدد_<slug>`/`تحقق_<slug>`)
  ونموذجها صنف، واختبارها بيأكد عليهم بالمفسر بـ `ارمي` عند الفشل.
- الصلاحيات بتتجمع من الميزات (خرائط → موقع، كاميرا → كاميرا،
  متصفح/متجر → انترنت…) وبتتكتب في `sahl.json` وكتلة التطبيق.
- أصل ثنائي مطلوب بـ `--assets images/hero.png` مبيتخترعش: بيطلع
  `hero.png.README.md` بيقول حط الملف الحقيقي هنا. JSON/SVG/نص
  بيتولدوا بداية صالحة.

## التبعيات: مقترحة مش مفروضة

كل ميزة ليها تبعيات مقترحة (media/music → media3، database → room،
notifications → workmanager، browser → webkit) بتظهر في الخطة وفي
`docs/features.md` وفي قسم `agent` في `sahl.json` — **ومش بتتضاف
لوحدها** عشان حجم APK وحصة النت. الإضافة صريحة بس:

```bash
python3 sahlc.py agent scaffold myapp --features media,database \
    --deps media3,room --json
python3 sahlc.py deps myapp --fetch   # التنزيل نفسه صريح، مرة واحدة
```

`--deps` بيقبل اسم كتالوج بإصدار مثبّت معروف (lottie, media3, room,
workmanager, webkit, material, credentials) أو إحداثيات كاملة
`group:artifact:version`. مكتبات من غير إصدار مثبّت معروف
(GeckoView/CameraX) لازم إحداثيات صريحة — شوف `docs/dependencies.md`.

## اللقطة: حقيقية أو فشل صريح

- اللقطة بـ `adb exec-out screencap -p` من محاكي/جهاز متصل، وبيتتحقق
  من توقيع PNG قبل ما تتسمى ناجحة. مفيش API لقطة جوه التطبيق في رن
  تايم سهل حالياً، فمش مدّعاة؛ `pipeline --screenshot` بيثبت الـAPK
  ويفتحه (`am start -n <package>/.MainActivity`) ويستنى `--wait`
  وبعدين يصور الشاشة الحالية — يعني اللقطة من جوه التطبيق فعلاً.
- adb بيتوجد من `--adb` أو `SAHL_ADB` أو PATH أو
  `.toolchain/android-sdk/platform-tools/adb`. مسار صريح غلط =
  فشل صريح، مش سقوط صامت لبديل.
- أسباب الفشل مصنّفة في JSON: `adb_missing`، `no_device`،
  `unauthorized` (وافق على تصحيح USB)، `offline`،
  `install_failed`، `launch_failed`، `screencap_failed`،
  `adb_failed` (منها مهلة `--timeout`، افتراضي 30 ثانية — محاكي
  معلّق مبيردش بيبان كده بصراحة). **مفيش صورة وهمية أبداً**، وفشل
  اللقطة في pipeline بيخلي `ok: false` حتى لو الـAPK اتبنى (وحجمه
  بيبقى مذكور في التقرير).
- ملحوظة تنفيذ: أوامر adb بتشتغل بملفات مؤقتة بدل pipes، لأن ديمون
  adb بيورث الـpipe وبيعلّق `subprocess.run` حتى بعد ما العميل يخلص.

## مانيفست الأدوات (شبيه MCP)

`tools/agent-tools.json` (أو `agent tools --json`) فيه 10 أدوات
(`sahl_agent_plan/scaffold/verify/pipeline/tools`، `sahl_screenshot`،
`sahl_check/build/test/doctor`) كل واحدة بأمرها ومخطط إدخال JSON
(`inputSchema`)، زائد قائمة الميزات والـpresets. ده ملف اكتشاف
للوكلاء، والمانيفست نفسه **مش خادم MCP حي** — التنفيذ الفعلي
بأوامر `sahlc.py` فوق. الخادم الحي موجود من موجة 23:
`python3 sahlc.py mcp --root مشروعك` (أدوات قراءة بس محصورة في
جذر + موارد توثيق + مطالبات، `docs/ai-mcp-web-wave23.md`).

## حدود صريحة

- صفحات الدفع/تسجيل الدخول/المساعد الذكي واجهات وخدمات بداية؛ بوابة
  الدفع الحقيقية والخادم ومفتاح API على الوكيل (المفتاح من تخزين
  آمن/بيئة بس) — مش مدّعى إنها شغالة جاهزة.
- `pipeline` من غير `--screenshot` برهان مفسر + بناء وفحص APK، مش
  برهان جهاز. اللقطة الناجحة برهان محاكي/جهاز متصل، واسم الجهاز
  (`serial`) في التقرير — متخلطش بينهم.
- `--force` في scaffold بيكتب فوق الملفات المولّدة بس؛ من غيره
  المجلد الموجود غير الفاضي بيترفض.
- الاختبارات: `python3 tests/test_wave13_agent.py` (بناء APK حقيقي
  اختياري بـ `SAHL_WAVE13_BUILD=1`).
