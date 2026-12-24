# دليل مجالات موجة H — ستة قوالب جديدة

كل مجال قالب شجرة كاملة جاهز للإنشاء والتخصيص، و6 برامج
أمثلة في `examples/programs17/` بنفس المجال. ابدأ من القالب
الأقرب لاحتياجك وعدّل الأسماء والحسابات، متبدأش من ملف واحد.

## تبرعاتي — `charity`

```bash
python3 sahlc.py new my-charity --template charity
```

حملات بهدف ومجمع: `إجمالي_تبرع_شهري` و`نصيب_أسرة_خيرية`
و`متبقي_هدف_حملة` و`تبرع_بعد_رسوم_منصة`، ونقاط عطاء
ونسبة اكتمال وعد تنازلي لإغلاق. حدوده: دفتر محلي، مش جمع
تبرعات رسمي ولا دفع — التبرع الحقيقي لجهة موثوقة برا التطبيق.
برامجه: `01-charity-monthly-total` لحد `31-charity-winter-blankets`.

## مخبزي — `bakery`

```bash
python3 sahlc.py new my-bakery --template bakery
```

إنتاج يومي: `دقيق_لأرغفة` و`إيراد_مخبز_يوم` و`هامش_رغيف_واحد`
و`صواني_لازمة_مخبز` (سقف قسمة)، ونسبة بيع وعد تنازلي لطلب
دقيق. حدوده: دفتر إنتاج محلي، مش مبيعات ولا مخزون رسمي.
برامجه: `02-bakery-flour-kilos` لحد `32-bakery-sugar-kilos`.

## ورشتي — `workshop`

```bash
python3 sahlc.py new my-workshop --template workshop
```

شغل إصلاح: `أجرة_إصلاح_ورشة` و`قطع_غيار_بعد_خصم`
و`زمن_إصلاح_كلي` و`عربون_ورشة_مطلوب`، ونسبة إنجاز وعد
تنازلي لتسليم. حدوده: دفتر شغل محلي، مش فاتورة ولا ضمان.
برامجه: `03-workshop-total-bill` لحد `33-workshop-tire-set`.

## متحفي — `museum`

```bash
python3 sahlc.py new my-museum --template museum
```

مخطط زيارة: `تذاكر_متحف_كلية` و`تذاكر_بعد_خصم_مجموعة`
و`جولات_يوم_متحف` و`سعة_قاعة_متبقية`، ونسبة امتلاء وعد
تنازلي لمعرض. حدوده: مش حجز تذكرة ولا أسعار حقيقية.
برامجه: `04-museum-family-tickets` لحد `34-museum-audio-guides`.

## فرحي — `wedding`

```bash
python3 sahlc.py new my-wedding --template wedding
```

تجهيز مناسبة: `تكلفة_ضيوف_فرح` و`طاولات_لازمة_فرح`
و`ميزانية_فرح_متبقية` و`عربون_قاعة_فرح`، ونسبة تجهيز وعد
تنازلي لليوم. حدوده: مخطط محلي، مش حجز قاعة ولا عقد مورد.
برامجه: `05-wedding-invitations` لحد `35-wedding-band-hours`.

## مغسلتي — `laundry`

```bash
python3 sahlc.py new my-laundry --template laundry
```

طلبات غسيل: `تكلفة_غسيل_كيلو` و`أكياس_لازمة_غسيل`
و`تكلفة_كي_قطع_غسيل` و`دورات_غسالة_لازمة`، ونسبة جاهزية
وعد تنازلي لاستلام. حدوده: دفتر طلبات محلي، مش مغسلة حقيقية.
برامجه: `06-laundry-week-cost` لحد `36-laundry-curtains-area`.

## قبل التسليم

```bash
python3 tools/template_domain_audit.py --check
python3 tools/template_starter_matrix.py
python3 tools/example_runner.py --only programs17
python3 sahlc.py all <project> -o app.apk
```

التحقق هنا مفسر وفحص وdoctor؛ تشغيل الهاتف الحقيقي خطوة
منفصلة متدعيش إنها اتعملت قبل ما تحصل.
