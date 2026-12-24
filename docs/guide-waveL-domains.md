# دليل مجالات موجة L — خياطة وورد ونحل وتخييم وطباعة ونظارات وقرطاسية وبيطري

ثمانية قوالب جديدة، كل واحد شجرة كاملة وبيحفظ محلياً بس.
ابدأ أي واحد فيهم بـ:

```bash
python3 sahlc.py new my-tailoring --template tailoring
python3 sahlc.py new my-florist --template florist
python3 sahlc.py new my-beekeeping --template beekeeping
python3 sahlc.py new my-camping --template camping
python3 sahlc.py new my-printing --template printing
python3 sahlc.py new my-optics --template optics
python3 sahlc.py new my-stationery --template stationery
python3 sahlc.py new my-veterinary --template veterinary
python3 sahlc.py doctor my-tailoring
python3 sahlc.py check my-tailoring
```

## إيه منطق كل مجال؟

- **خياطتي `tailoring`** — قماش فستان بالمتر، أزرار لازمة،
  باقي عربون، وبكرات خيط من عدد الغرز. حدوده: مش محل
  خياطة حقيقي ولا حجز موعد قياس ولا دفع عربون.
- **وردي `florist`** — سيقان بوكيهات، شرائط لف، باقي حساب،
  ومزهريات لازمة. حدوده: مش محل ورد حقيقي ولا توصيل
  بوكيه ولا دفع.
- **منحلي `beekeeping`** — براويز خلايا، عسل موسم، سكر
  تغذية، وصناديق عسل. حدوده: مش إرشاد تربية نحل رسمي
  ولا بيع عسل ولا تشخيص مرض خلية.
- **تخييمي `camping`** — ماء رحلة (لتر × أشخاص × أيام)،
  ليالي خيام، غاز موقد، وشنط لازمة بالوزن. حدوده: مش
  حجز موقع تخييم ولا دليل سلامة برية ولا تصريح محمية.
- **مطبعتي `printing`** — صفحات نسخ، حبر بالمللي، باقي
  حساب، ورزم ورق. حدوده: مش مطبعة حقيقية ولا طلب
  طباعة أونلاين ولا دفع.
- **نظارتي `optics`** — عدسات طلبات، إطارات رفوف، باقي
  حساب، وعلب نظارات. حدوده: مش كشف نظر ولا تشخيص عين
  ولا طلب نظارة من محل حقيقي.
- **قرطاسيتي `stationery`** — كشاكيل طلاب، أقلام علب،
  باقي حساب، وكراتين أصناف. حدوده: مش محل قرطاسية
  حقيقي ولا طلب أونلاين ولا دفع.
- **بيطريتي `veterinary`** — جرعات تطعيم، أكل شهري
  بالجرام، باقي زيارة، وأقفاص نقل. حدوده: مش تشخيص
  بيطري ولا وصف علاج ولا حجز عيادة حقيقية.

كل خدمة مجال فيها كمان نقاط متابعة ونسبة تقدم وأيام
متبقية ووصف قرب، وكلها دوال نقية متجربة باختبار المنطق
جوه كل قالب.

## برامج تبدأ منها

`examples/programs18/` فيه 6 برامج لكل مجال (48 كلهم)،
زي قماش فساتين وسيقان بوكيهات وعسل موسم وماء رحلة
وصفحات طباعة وعدسات نظارات وكشاكيل طلاب وجرعات تطعيم:

```bash
python3 sahlc.py run examples/programs18/01-tailoring-fabric-meters.sahl
python3 tools/example_runner.py --only programs18
```

## تعديل آمن

- غيّر الألوان من `design/tokens.json` و`src/themes/theme.sahl`
  مع بعض، وشغل `python3 tools/template_palette_audit.py --check`
  و`python3 tools/template_icon_audit.py --check`.
- ضيف حساب مجال جديد في `src/services/<template>.sahl` باسم
  مميز، وشغل `python3 tools/template_domain_audit.py --check`
  عشان تتأكد إنه مش مكرر في قالب تاني.
- أي مفتاح تخزين جديد بيعدي على `احفظ_قيمة/اقرا_قيمة` عشان
  ياخد بادئة القالب، واتأكد بـ
  `python3 tools/template_storage_key_audit.py --check`.
- صلاحية جديدة تتكتب في `sahl.json` و`config/app.json`
  وسطر `صلاحية` في `src/main.sahl`، واتأكد بـ
  `python3 tools/template_permission_audit.py --check`.
