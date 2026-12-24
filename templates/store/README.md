# قالب متجري — Sahl Template: store

قالب متجر: منتجات بأقسام وبحث، سلة محفوظة على الجهاز بإجمالي وخصم حسب القيمة، وصفحة سلة بملخص الطلب.

## البداية السريعة

```bash
# إنشاء مشروع جديد من القالب ده
python3 ../../sahlc.py new my-store --template store

# أو تشغيل القالب نفسه بالمفسر وبناء APK
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/store.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية والسلة وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/product.sahl` ومنطق
  وحسابات نقية في `src/services/cart.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `sage` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

المنتجات والأسعار عينة محلية، والدفع مش مربوط بأي بوابة. اربط API منتجات ودفع حقيقي وتحقق من الأسعار على الخادم قبل النشر.

التفاصيل في [docs/README.md](docs/README.md).
