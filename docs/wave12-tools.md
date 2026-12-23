# أدوات موجة 1.2 — صحة وأداء وقياسات (Track C)

وحدة جديدة واحدة `sahl_lang/wave12_tools.py` + سكربت قياسات
`benchmarks/wave12_bench.py`. كل دالة بتاخد ملف `.sahl` أو مجلد
مشروع وبترجع `dict` جاهز JSON، و`format_arabic(report)` بيحوله
لنص عربي. مفيش كتابة في المشروع ولا شبكة: فحص وقراءة بس
(القياسات بتترجم Java في مجلد مؤقت وبتتمسح).

الاختبارات: `tests/test_wave12_tools.py` (12 مجموعة بمشاريع مؤقتة؛
قياس Java الكامل بـ javac اختياري بـ `SAHL_WAVE12_JAVA_BENCH=1`
عشان مجموعة الاختبارات العادية تفضل سريعة).

## الدوال

| الدالة | بترجع |
|---|---|
| `project_health(target)` | تقرير شامل + درجة 0–100 بخصومات محدودة لكل قسم + كل الأقسام تحت `sections` |
| `code_metrics(target)` | أسطر (كود/تعليق/فاضي)، دوال، أصناف، تعقيد دوري تقريبي لكل دالة، دوال/ملفات طويلة |
| `unused_imports(target)` | مكتبة قياسية ولا اسم منها مستخدم، ملف مستورد ولا تعريف منه مستخدم في باقي المشروع، مكرر، ناقص (خطأ) |
| `todo_scan(target)` | TODO/FIXME/HACK/XXX بملف وسطر |
| `permission_audit(target)` | معلنة (`sahl.json` + `صلاحية`) مقابل مستخدمة (نداءات معروفة + `BUILTIN_PERMISSIONS` + integrations): معلنة غير مستخدمة، مستخدمة غير معلنة، حساسة |
| `asset_audit(target)` | أحجام أصول، كبيرة (>500KB/>2MB)، مكررة المحتوى (md5)، فاضية، غير مرجعية حرفياً، مرجعية ناقصة على القرص |
| `dependency_report(target)` | تبعيات `sahl.json` من `deps.parse_dependencies` (من غير شبكة): ترخيص ونوعه، حجم تقريبي من الكتالوج، حجم محلي فعلي، `libs/` |
| `dead_code(target)` | دوال/أصناف/طرق غير مستخدمة من AST + غير قابلة للوصول من الجذور + واجهة عامة غير مستخدمة داخلياً لوحدها |
| `duplicate_blocks(target, min_lines=6)` | كتل أسطر مطبعة (من غير تعليقات/فراغات) مكررة بمواضعها |
| `security_scan(target)` | مفاتيح بصيغ معروفة (sk-/ghp_/AKIA/JWT/PEM/Bearer)، إسناد سري حرفي، `http://` مكشوف (المحلي معلومة)، نداءات تنفيذ كود (`نفذ_امر`/`شغل_كود_سهل`/`اضافة_متصفح`…) — الأسرار مقنّعة في التقرير |
| `accessibility_lint(target)` | زر/شريحة/عنصر قائمة/تنقل/صفحة/عنوان بنص فاضي (= `contentDescription` فاضي)، زر أيقونة بس، حقل من غير تلميح، متحرك/صورة من غير `وصف_وصول` |
| `i18n_check(target)` | مفاتيح ناقصة لكل لغة، مستخدمة غير معرفة، معرفة غير مستخدمة، اختلاف `{متغيرات}`، صيغ جمع من غير `other`، نصوص واجهة حرفية مع وجود locales |
| `build_size_estimate(target)` | تقدير debug/release بنطاق ±35% وتفصيل (أساس runtime معاير + مصدر + أصول مضغوطة + تبعيات) + APKs موجودة فعلاً |
| `run_benchmarks(quick, reps, include_java, include_kotlin)` | قياسات تحت |
| `profiler_summary(target, top)` | ملخص فوق `debug_tools.profile_file`: أسخن دالة/سطر ونسب واقتراحات |
| `cli_main(argv)` | واجهة أوامر جاهزة للدمج (تحت) |
| `format_arabic(report)` | أي تقرير فوق → نص عربي |

أكواد الملاحظات ثابتة ببادئة `W12-` (مثال `W12-DEAD`،
`W12-SEC-KEY`، `W12-PERM-UNUSED`، `W12-I18N-MISSING`) وكل ملاحظة
`{code, severity: error|warning|info, message, file, line}`.

## درجة الصحة

100 ناقص خصومات: خطأ 8، تحذير 3، معلومة 0.5 — بس بسقف لكل قسم
(أمان 30، مقاييس 15، استيرادات/صلاحيات/أصول/تبعيات/ميت/وصول/
i18n عشرة، تكرار/TODO/حجم خمسة) عشان قسم واحد ميوقعش الدرجة
كلها. الدرجة مؤشر فرز أولي، مش حكم جودة ولا بديل عن
`doctor`/`check`/`test`. مثال حقيقي: `examples/showcase` درجته
94 والتحذيرين استيرادا `themes/theme.sahl` و`models/item.sahl`
اللي تعريفاتهم فعلاً مش مستخدمة في أي ملف تاني.

## تقدير الحجم — معايرة صريحة

الأساس من `docs/release-sizes.md` (بناء موحد 1.0): تطبيقات من غير
تبعيات تقيلة debug ‏~213–263KB وrelease بـ R8 ‏~77–129KB، فالنموذج
أساسه 215KB/80KB + مساهمة مصدر + أصول بنسب ضغط حسب النوع
(png/mp3 ‏0.98، json/txt ‏0.35، خطوط 0.70) + تبعيات تقريبية
(release بياخد 40% منها افتراضاً معلناً لانكماش R8). النطاق
±35% جزء من النتيجة. ده تقدير قبل البناء، مش حجم APK حقيقي —
والتبعيات التقيلة (Gecko ~94MB، Lottie) بتغير الصورة جذرياً.

## القياسات

```bash
python3 benchmarks/wave12_bench.py            # كامل
python3 benchmarks/wave12_bench.py --quick    # أحجام صغيرة
python3 benchmarks/wave12_bench.py --quick --json --out /tmp/b.json
python3 benchmarks/wave12_bench.py --quick --no-java
```

نفس الخوارزمية والمدخل في الكل (فيبوناتشي/حلقة/فرز/تجميع نص)،
إحماء + وسيط، والنتائج (checksum) لازم تتطابق وإلا الشغل بيتميز
`valid=False` وكود الخروج 1. السكربت مبيكتبش
`benchmarks/results.json` (ده بتاع `run.py`)؛ الكتابة بـ `--out` بس.

- **مفسر سهل**: توقيت داخل العملية. بطيء ومعلن — للمعاينة والتعلم.
- **Python**: خط أساس مرجعي بس، مش هدف منافسة.
- **Java المولّدة**: نفس مصدر سهل بيتحول بـ `transpile` وبيترجم
  بـ javac مع `runtime/` و`android.jar` وبيتنادى بالانعكاس على
  JVM سطح مكتب (HotSpot). ده وكيل لمسار الكود المترجم في APK،
  **مش رقم هاتف** (ART مختلف). لو الأدوات ناقصة بيتقال السبب.
- **Kotlin**: كود يدوي مكافئ بس لو `kotlinc` موجود فعلاً، وبيتسمى
  «يدوي مكافئ، مش مولّد من سهل» في كل مخرج. في بيئة التطوير
  الحالية `kotlinc` مش موجود، فالنتيجة «غير متاح» من غير رقم.

تشغيلة سريعة موثقة (2026-12-23، Linux x86_64، Python 3.12.3،
وسيط 3 بعد إحماء، حمل الجهاز وقتها غير مضمون):

| الشغل | مفسر سهل | Python | Java مولّدة |
|---|---|---|---|
| فيبوناتشي (18) | 213.4ms | 0.46ms | 0.23ms |
| حلقة (20 ألف) | 113.6ms | 1.76ms | 11.8ms |
| فرز (ألف) | 7.5ms | 0.27ms | 5.4ms |
| نصوص (ألف) | 3.7ms | 0.06ms | 0.98ms |

الأحجام السريعة صغيرة فزمن الإحماء/الانعكاس بيبان في Java؛
الأرقام الكاملة الموثقة في `docs/benchmarks.md` من `run.py`.

## حدود صريحة

- التحليل ثابت بالاسم على AST كل ملف: نداء ديناميكي (اسم في نص،
  انعكاس، واجهة خارجية) ممكن يخلي عنصر يبان ميت/غير مستخدم وهو
  حي — النتائج تحذيرات للمراجعة، مش أوامر حذف. الاسم الظاهر كنص
  بيتميز `possibly_dynamic`.
- ملف مستورد تعريفاته العليا واجهة عامة: بتتذكر
  `exported_unused_internally` ومش بتتحسب ميتة.
- التعقيد تقريبي (فروع + و/أو + شرطي، من غير المتداخل) وطول
  الدالة من أول سطر لآخر جملة.
- فحص الوصول للنصوص الحرفية بس؛ التباين وحجم اللمس وترتيب
  التركيز محتاجين جهاز/محاكي. النص الديناميكي بيتحسب
  `dynamic_labels` مش خطأ.
- مسح الأمان أنماط: غياب النتائج مش إثبات أمان.
- الصلاحية لتبعية/ميزة ديناميكية ممكن تبان غير مستخدمة وهي
  لازمة؛ والمستخدمة غير المعلنة البناء بيضيفها تلقائياً أصلاً،
  فهي معلومة شفافية مش خطأ.

## نقاط الدمج في CLI (للمدمج — الملف ده مبيعدلش cli.py)

`cli_main` جاهز كما هو، فالدمج الأصغر أمر جامع واحد أو أوامر
فرعية بتمرر نفس الوسائط:

```python
# مقترح في sahl_lang/cli.py: أوامر فرعية بسيطة
for _name, _help in [
        ("health", "تقرير صحة مشروع ودرجة"),
        ("audit", "نفس health (اسم بديل)"),
        ("metrics", "مقاييس كود وتعقيد تقريبي"),
        ("deadcode", "دوال/أصناف غير مستخدمة"),
        ("duplicates", "كتل مكررة"),
        ("security", "مسح أسرار/http/تنفيذ كود"),
        ("a11y", "فحص إمكانية وصول ثابت"),
        ("i18n", "مفاتيح ترجمة ناقصة/زايدة"),
        ("size", "تقدير حجم APK"),
        ("bench", "قياسات مفسر/Python/Java مولّدة")]:
    p = sub.add_parser(_name, help=_help)
    p.add_argument("target", nargs="?", default=".")
    p.add_argument("--json", action="store_true")
    p.add_argument("--quick", action="store_true")
    p.add_argument("--fail-under", type=float, default=None)
# وفي التنفيذ:
#   from .wave12_tools import cli_main as wave12_cli
#   return wave12_cli([args.cmd, args.target]
#                     + (["--json"] if args.json else [])
#                     + (["--quick"] if args.quick else [])
#                     + (["--fail-under", str(args.fail_under)]
#                        if args.fail_under is not None else []))
```

أوامر `cli_main` الكاملة: `health audit metrics deadcode
duplicates security a11y i18n permissions assets deps-report
imports todos size bench profile-summary`، بخيارات `--json
--quick --reps --no-java --no-kotlin --top --min-lines
--fail-under`. كود الخروج: 0 سليم، 1 أخطاء في التقرير أو درجة
تحت `--fail-under` أو checksum قياس مش متطابق، 2 مسار مش موجود.

تنبيه دمج: اسم `profile-summary` مقصود عشان ميتصادمش مع أمر
`profile` الموجود، و`deps-report` عشان `deps` الموجود.
