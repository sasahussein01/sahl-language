<div align="center">

<img src="assets/logo.png" width="120" alt="Sahl logo">

# لغة سهل — Sahl Language

**لغة برمجة عربية مصرية بتبني تطبيقات أندرويد حقيقية (APK)**
واجهة Material 3 هادية تلقائياً · أيقونات Material رسمية · حركة وLottie · صلاحيات وAPIs الهاتف بعمق

[![Tests](https://img.shields.io/badge/tests-416%20passing-2F6B45)](#)
[![APK](https://img.shields.io/badge/Yawmy%20APK-152KB-2F6B45)](#)
[![Studio](https://img.shields.io/badge/Sahl%20Studio-85KB-2F6B45)](#)

</div>

> **بصراحة من الأول:** مفيش لغة أقوى من نظام أندرويد نفسه. أي لغة — Java أو Kotlin أو
> C++ — بتشتغل جوه حدود النظام وصلاحياته، والمستخدم لازم يوافق على الصلاحيات الحساسة.
> «سهل» بتديك أعمق وصول ممكن من الطريق الرسمي: بتتحول لـ Java/Android APIs مباشرة،
> وكل صلاحيات وAPIs الهاتف متاحة من كود سهل، وطريق JNI/Native موجود في الخطة للأجزاء
> اللي محتاجة سرعة قصوى. الفرق إنك بتكتب بالمصري وبتصميم جاهز هادي.


## جديد في 0.4.1 — محرر وترمينال وأبيض وأسود
- **استوديو سهل برو** `examples/dev-studio/`: محرر كود احترافي (تلوين كود،
  أرقام أسطر، حفظ/أمثلة/تشغيل) وترمينال شل أندرويد حقيقي من غير روت،
  5 صفحات وصفحة إعدادات، ألوان أبيض وأسود فاتح وداكن — APK ‏116KB.
- مكونات لغة جديدة: `محرر_كود` و`ترمينال` و`نفذ_امر` و`شغل_كود_سهل` و
  `بدل_السمة` وسمتا `mono-light` و`mono-dark`.

## جديد في 0.4 — منظومة كاملة متعددة المجلدات

سهل بقت منظومة: **209 ملف و17,862 سطر** (من غير أدوات البناء والمخرجات)،
و**416 اختبار** ناجح في 5 مجموعات.

- **مترجم مقسم لوحدات** `sahl_lang/` (14 وحدة، 3,315 سطر): lexer وparser
  وفحص دلالي ومفسر ومولد كود ونظام مشاريع ومنشئ قوالب.
- **مشاريع متعددة الملفات**: `استورد "screens/home.sahl"` بمسارات نسبية،
  كشف دورات، وإعدادات `sahl.json` (اسم/حزمة/سمة/صلاحيات/تكاملات/إعادة تحميل).
- **إنشاء مشروع**: `python3 sahlc.py new myapp --template app` بيولد شجرة كاملة
  (شاشات/مكونات/خدمات/نماذج/ثيمات/تصميم/أصول/اختبارات/توثيق/إعدادات/build).
- **تنقل وحوارات ومكونات**: `صفحة` و`شريط_تنقل` و`تبويبات` و`درج` و`تنقل/ارجع`
  و`حوار/تأكيد/شيت/تنبيه` عصرية مدورة، و`قائمة/بحث/بروفايل/شريحة/فاصل/شارة`.
- **تصميم فريد**: سمات `سمة "sage|night|sand|ocean"` أو ألوان مخصصة،
  حركة `حرك "ظهور"`، معاينة حية `preview`، معرض مكونات `gallery`،
  ونظام تصميم كامل في `design/` (توكنز وثيمات وأيقونات وحركة).
- **مكتبة قياسية موسعة** `stdlib/`: 8 وحدات سهل بـ174 دالة (رياضيات متقدمة،
  نصوص، قوائم، وقت، تحقق مصري، تنسيق، تخزين، إحصاء).
- **تكاملات APIs** `integrations/`: شبكة/JSON وطقس Open-Meteo من غير مفتاح
  وSQLite وحساسات وموقع وكاميرا ورسوم وصور — كتالوج متبحث بتراخيص وحالات صريحة،
  و9 كلاسات Java مترجمة ومتجربة، ودوال `اجلب_رابط/طقس/حساسات/احفظ_في_قاعدة` في المترجم.
- **تطبيق كبير حقيقي** `examples/large-app/` «يومي»: 41 ملف، 30 ملف سهل،
  8 صفحات (ترحيب/رئيسية/مصروفات/مهام/ملاحظات/إحصائيات/بروفايل/إعدادات)،
  شريط تنقل وحوارات وشيتات وبحث — بيتبني APK ‏152KB.
- **قوالب** `templates/`: 4 قوالب مشاريع كاملة، و**توثيق** `docs/` بـ9 أدلة عربية.

```bash
python3 sahlc.py new myapp --template app   # مشروع جديد متعدد المجلدات
python3 sahlc.py check examples/large-app   # فحص دلالي
python3 sahlc.py tree examples/large-app    # شجرة المشروع والعدّ
python3 sahlc.py preview examples/large-app # معاينة حية (بيانات)
python3 sahlc.py build examples/large-app -o Yawmy.apk
python3 sahlc.py gallery                    # معرض مكونات
```

## إزاي تعمل برنامج بلغة سهل؟

عندك طريقتين، والاتنين شغالين:

### الطريقة الأولى: من موبايلك (استوديو سهل) — من غير كمبيوتر
1. ثبّت **SahlStudio.apk** (85KB).
2. اكتب كودك في المحرر، أو اختار مثال جاهز.
3. اضغط **تشغيل**: البرنامج بيشتغل فوراً في المعاينة والمخرجات.
4. اضغط **بناء APK**: بيجهز مشروع فيه كودك وملف GitHub Actions.
5. ارفع المشروع على GitHub من متصفح الموبايل وفعّل Actions،
   وهيتبني APK حقيقي على السحابة وتنزّله جاهز للتثبيت.

### الطريقة التانية: بالمترجم (كمبيوتر أو سحابة)
```bash
python3 sahlc.py run examples/calculator.sahl          # تشغيل بالمفسر
python3 sahlc.py build examples/pro_app.sahl -o app.apk  # بناء APK حقيقي
python3 sahlc.py export examples/pro_app.sahl -o project.zip  # مشروع + GitHub Actions
```
البناء محتاج JDK 17 وAndroid SDK (platform 34 + build-tools 34)،
أو مجلد `.toolchain` جنب `sahlc.py`. خط البناء:
`سهل → Java → javac → d8 (dex) → aapt2 → zipalign → apksigner`

## مثال كامل: تطبيق حقيقي

```sahl
تطبيق "سهل برو" {
    صلاحية "اهتزاز"
    صلاحية "اشعارات"

    متغير العداد = رقم(اقرا("العداد", "0"))

    بطاقة {
        متحرك "نجاح"
        عنوان "أهلا بيك في سهل برو"
        وصف "واجهة Material 3 هادية وأيقونات رسمية وحركة ناعمة."
    }

    بطاقة {
        عنوان "العداد"
        متغير العرض = نص_عرض(نص(العداد))
        صف {
            زر "زوّد" ايقونة "add" {
                العداد += 1
                حدث(العرض, نص(العداد))
                احفظ("العداد", نص(العداد))
                اهتز(30)
            }
            زر "صفّر" ايقونة "delete" {
                العداد = 0
                حدث(العرض, "0")
            }
        }
        زر "معلومات الجهاز" ايقونة "smartphone" {
            اطبع معلومات_الجهاز()
        }
        زر "ابعت إشعار" ايقونة "notifications" {
            اطلب_اذن("اشعارات")
            اشعار("سهل برو", "الإشعار ده جاي من كود سهل")
        }
    }
}
```
المثال الكامل في `examples/pro_app.sahl` وبيتبني APK حجمه **61KB بس**.

## اللغة

| سهل | English | المعنى |
|---|---|---|
| `متغير س = 5` | `let x = 5` | متغير |
| `اطبع س` | `print x` | طباعة |
| `لو ... { } ولا { }` | `if / else` | شرط |
| `كرر i من 1 الى 10 { }` | `for i from 1 to 10` | حلقة |
| `كرر عنصر في قائمة { }` | `for item in list` | مرور على قائمة |
| `طالما ... { }` | `while` | حلقة بشرط |
| `دالة جمع(أ، ب) { رجع أ + ب }` | `fun` | دالة |
| `صح / غلط / فاضي` | `true/false/null` | قيم منطقية |

أنواع: أرقام، نصوص، قوائم `[1, 2]`، قواميس `{"الاسم": "مصطفى"}`.
دوال جاهزة: `طول`، `ضيف`، `نص`، `رقم`، `نوع`، `مدى`.

### واجهة Material 3 تلقائياً
`تطبيق`، `بطاقة`، `صف`، `عمود`، `عنوان`، `وصف`، `زر "نص" ايقونة "اسم"`،
`نص_عرض` + `حدث`، `حقل_ادخال` + `قيمة_الحقل`، `مسافة`، `متحرك` (Lottie).
التصميم الافتراضي: Material 3 هادي (Sage)، لون واحد، مساحات واسعة،
أزرار صغيرة منسقة مدوّرة بالكامل، أيقونات Material Symbols الرسمية
(45 أيقونة بأسماء إنجليزية وعربية)، **من غير أي إيموجي**، حركة دخول
ناعمة واهتزاز لمسي خفيف، ودعم RTL كامل.

### قدرات الهاتف والصلاحيات
`صلاحية "اهتزاز/اشعارات/كاميرا/موقع/ميكروفون/جهات/صور/انترنت"` بتتولد
في الـManifest تلقائياً، و`اطلب_اذن("...")` بيطلبها وقت التشغيل.
دوال: `اهتز`، `اشعار`، `معلومات_الجهاز` (الموديل، أندرويد، المعالج،
البطارية، الرام)، `احفظ/اقرا` (تخزين دائم)، `شارك`، `افتح_رابط`.

## إزاي بتشتغل من جوه؟

1. **Lexer** يقطّع الكود لرموز، **Parser** يبني شجرة معنى (AST).
2. **المفسر** (`sahl.py` + نسخة Java جوه الاستوديو) ينفذ مباشرة للتجربة السريعة.
3. **المحوّل** (`transpiler.py`) يحوّل نفس الـAST لكود Java بيستخدم
   مكتبة تشغيل `com.sahl.runtime` (واجهة M3 + APIs)، وبعدين أدوات
   أندرويد الرسمية تبني APK موقّع جاهز للتثبيت.
4. الأداء: الكود المتحول Java أصلي بيشتغل على ART زي أي تطبيق،
   والمكتبة صغيرة (APK كامل 61KB). أجزاء السرعة القصوى طريقها JNI/C++
   من نفس المكتبة — دي خطوة جاية في الخطة، مش موجودة دلوقتي.

## الملفات

- `sahl.py` — المفسر (Lexer + Parser + Interpreter + REPL)
- `transpiler.py` — محوّل سهل → Java/Android
- `sahlc.py` — مترجم CLI: `run` / `build` (APK) / `export` (GitHub Actions)
- `runtime/` — مكتبة تشغيل أندرويد (Material 3 UI + أيقونات + APIs)
- `studio-src/` — استوديو سهل (محرر + مفسر Java + معاينة + تصدير)
- `examples/` — `expenses.sahl` تطبيق «مصروفاتي» كامل، `pro_app.sahl`، آلة حاسبة، لعبة تخمين، مهام
- `tests/` — 40 اختبار: `python3 tests/test_sahl.py`
- `dist/` — APKs جاهزة: `SahlPro.apk` و`SahlStudio.apk`

## حدود صريحة وخطوات جاية

- دي نسخة 0.4 (اللي قبلها 0.3 كانت: فيها أصناف (`صنف`) ومعالجة أخطاء (`حاول/امسك/اخيرا`) ومكتبات (`استورد رياضيات/نصوص/قوائم/وقت`) ودوال مجهولة وتلميحات أنواع وشغل غير متزامن (`بعد/خلفية`) وشريط تقدم ومفتاح. لسه مفيش وراثة ولا generics كاملة ولا مكتبات خارجية من الإنترنت. المواصفة الكاملة في `SPEC.md`.
- مكوّن `متحرك` مشغّل Lottie مبسط مدمج (حركة هادية جاهزة)،
  مش مكتبة Lottie الكاملة — دمجها خطوة جاية.
- التوقيع بمفتاح تجريبي؛ للنشر على المتجر محتاج مفتاحك الخاص.
- الخطة: JNI/Native للأداء الأقصى، كلاسات، مكتبات، وضع ليلي،
  ومحرر أذكى في الاستوديو (تلوين كود وإكمال تلقائي).

## English summary

**Sahl** is an Egyptian-Arabic programming language that builds real
Android APKs. Write apps with Arabic keywords, get a calm Material 3 UI
with official Material Symbols icons, motion and a Lottie-style
component by default, plus deep Android APIs (vibration, notifications,
device info, storage, sharing, runtime permissions) — all through
official Android APIs and permissions. Run instantly in **Sahl Studio**
on your phone, export a project, and build a signed APK on GitHub
Actions without a computer, or use the `sahlc.py` compiler CLI locally.
Sample APKs are 61-68KB; Studio is 85KB. v0.4 adds multi-file projects, navigation/dialogs/components DSL, themes, scaffolder, stdlib modules, integrations and a large multi-page sample app; v0.3 added classes, try/catch/finally, throw, imports (math/strings/lists/time stdlib), lambdas, type hints, async (after/background), progress bar and switch UI. Full spec in SPEC.md. Honest limits: no language can
exceed Android OS limits or bypass user permission consent; JNI/native
bridges, classes and full Lottie are on the roadmap.

## التراخيص
أيقونات Material Symbols من Google بترخيص Apache-2.0.
تصميم الواجهة بيتبع معيار Premium App Design (هادي، لون واحد، مساحات).
