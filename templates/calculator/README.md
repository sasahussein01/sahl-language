# قالب حاسبتي — Sahl Template: calculator

قالب آلة حاسبة: عمليتان واختيار عملية وسجل نتائج محفوظ وآخر نتيجة.

## البداية السريعة

```bash
# تشغيل فوري بالمفسر
python3 ../../sahlc.py run src/main.sahl

# بناء APK حقيقي
python3 ../../sahlc.py build src/main.sahl -o build/calculator.apk
```

## إيه جوه القالب؟

- شاشة رئيسية كاملة في `src/screens/home.sahl` بحالة محفوظة
  على الهاتف وواجهة Material 3 هادية وأيقونات رسمية.
- نموذج بيانات كصنف في `src/models/item.sahl` وخدمة تخزين
  وحسابات في `src/services/storage.sahl`.
- ثيم جاهز في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl`.

التفاصيل الكاملة في [docs/README.md](docs/README.md)،
ونظام التصميم العام في `../../design/`، والمكتبة القياسية
في `../../stdlib/`.

## شجرة كاملة (موجة 40)

القالب بقى شجرة كاملة بالهيكل القياسي: 3 صفحات (رئيسية
وتفاصيل وإعدادات) وشريط تنقل، `src/state.sahl`، خدمة مجال
`src/services/calculator.sahl`، بطاقة مجال
`src/components/calc_card.sahl`، واختبار دخان
`tests/smoke.sahl` جنب اختبارات المنطق. إنشاء مشروع منه:
`python3 ../../sahlc.py new my-calculator --template calculator`.

## حدود صريحة

دي حاسبة أساسية محلية، مش آلة علمية معتمدة ولا بديل مراجعة حسابات مالية مهمة.
