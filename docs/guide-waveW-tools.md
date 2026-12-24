# دليل أدوات موجة W

ست أدوات تدقيق جديدة للقوالب والتوثيق. كلها بتقبل
`--json` لتقرير منظم و`--check` لكود خروج 1 عند الكسر،
وبتشتغل من جذر الريبو من غير شبكة.

## عناوين الصفحات

```bash
python3 tools/template_page_title_audit.py [--json] [--check]
```

عناوين `صفحة` في `src/main.sahl` لازم تطابق عناصر شريط
التنقل بالترتيب، ومفيش عنوان مكرر جوه القالب، والاسم
العربي `nameAr` مميز بين القوالب. أول صفحة مختلفة عن
الاسم العربي في القوالب القديمة ملاحظة مش كسر.

## شكل النموذج

```bash
python3 tools/template_model_shape_audit.py [--json] [--check]
```

كل قالب عنده نموذج صنف في `src/models/` بدالة `انشئ`
وحقول ودوال من غير تكرار داخلي. الشكل القياسي الجديد
3 حقول و4 دوال؛ انحراف القوالب القديمة ملاحظة، وتكرار
أسماء الحقول والدوال المميزة عبر القوالب بيُبلَّغ.

## شرائح الشاشة الرئيسية

```bash
python3 tools/template_home_chip_audit.py [--json] [--check]
```

أول شريحة في home هي شريحة المجال ولازم تكون مميزة
حرفياً بين القوالب. الشرائح العامة (عد تنازلي، نقاط
متابعة) مسموحة، والمكررة جوه نفس الشاشة كسر.

## عينات البطاقات

```bash
python3 tools/template_card_sample_audit.py [--json] [--check]
```

أسماء بطاقات العينة في home مميزة جوه القالب وبين
القوالب، وأيامها موجبة ومميزة جوه القالب عشان حالات
القرب تتعرض بتنوع.

## شكل الإعدادات

```bash
python3 tools/template_settings_shape_audit.py [--json] [--check]
```

مفتاحا إشعارات واهتزاز في شاشة الإعدادات، بمتغيرات
مسبوقة باسم القالب وحفظ بمفتاحي «اشعارات» و«اهتزاز»
عبر خدمة التخزين المسبوقة. غياب مفتاح كسر؛ متغيرات
من غير لاحقة أو مفاتيح ناقصة ملاحظة تاريخية.

## أوامر التوثيق

```bash
python3 tools/docs_template_command_audit.py [--json] [--check]
```

كل `--template <name>` في `docs/*.md` لازم يكون قالباً
مسجلاً في السقالة، وكل مسار
`examples/programs*/<file>.sahl` مذكور في التوثيق لازم
يكون ملفاً موجوداً. أمر وهمي أو مسار مكسور بيكسّر
`--check`.

## تشغيل الكل قبل التسليم

```bash
for t in template_page_title_audit template_model_shape_audit \
         template_home_chip_audit template_card_sample_audit \
         template_settings_shape_audit docs_template_command_audit; do
  python3 tools/$t.py --check || echo "كسر في $t"
done
```
