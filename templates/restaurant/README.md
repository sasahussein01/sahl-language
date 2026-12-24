# قالب مطعمي — Sahl Template: restaurant

قالب مطعم: قائمة أطباق بأقسام وأسعار، طلب محفوظ محلياً بخدمة وتوصيل، وحجز طاولة تجريبي.

## البداية السريعة

```bash
# إنشاء مشروع جديد من القالب ده
python3 ../../sahlc.py new my-restaurant --template restaurant

# أو تشغيل القالب نفسه بالمفسر وبناء APK
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/restaurant.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وطلبي وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/dish.sahl` ومنطق
  وحسابات نقية في `src/services/orders.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `sand` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

القائمة والأسعار عينة محلية، والطلب والحجز مش بيوصلوا لمطبخ حقيقي. اربط نظام طلبات ودفع ومخزون حقيقي قبل النشر، واعرض مسببات الحساسية بوضوح.

التفاصيل في [docs/README.md](docs/README.md).
