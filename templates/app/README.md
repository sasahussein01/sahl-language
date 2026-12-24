# قالب تطبيقي — Sahl Template: app

قالب تطبيق عام متعدد الصفحات: رئيسية واستكشف وإعدادات، شريط تنقل سفلي، وحوار تأكيد — كلها بالمكونات الحالية.

## البداية السريعة

```bash
# تشغيل فوري بالمفسر
python3 ../../sahlc.py run src/main.sahl

# بناء APK حقيقي
python3 ../../sahlc.py build src/main.sahl -o build/app.apk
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
`src/services/app.sahl`، بطاقة مجال
`src/components/item_card.sahl`، واختبار دخان
`tests/smoke.sahl` جنب اختبارات المنطق. إنشاء مشروع منه:
`python3 ../../sahlc.py new my-app --template app`.

## حدود صريحة

ده قالب بداية عام محلي، مش تطبيق جاهز للنشر من غير ما تضيف منطق مجالك وتراجعه على هاتف حقيقي.
