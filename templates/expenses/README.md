# قالب مصروفاتي — Sahl Template: expenses

قالب متتبع مصروفات: فئات وميزانية شهرية وشريط تقدم وسجل محفوظ ومشاركة ملخص.

## البداية السريعة

```bash
# تشغيل فوري بالمفسر
python3 ../../sahlc.py run src/main.sahl

# بناء APK حقيقي
python3 ../../sahlc.py build src/main.sahl -o build/expenses.apk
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
`src/services/expenses.sahl`، بطاقة مجال
`src/components/expense_card.sahl`، واختبار دخان
`tests/smoke.sahl` جنب اختبارات المنطق. إنشاء مشروع منه:
`python3 ../../sahlc.py new my-expenses --template expenses`.

## حدود صريحة

ده دفتر مصروفات محلي، مش بنك ولا محفظة ولا دفع حقيقي؛ أرقامك على جهازك بس.
