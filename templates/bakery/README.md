# قالب مخبزي — Sahl Template: bakery

قالب مخبز: دقيق أرغفة وإيراد يوم وهامش رغيف وصواني لازمة محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-bakery --template bakery
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/bakery.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/bake_order.sahl` ومنطق
  وحسابات نقية في `src/services/bakery.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر إنتاج وحسابات محلي، مش نظام مبيعات ولا مخزون رسمي ولا طلب أونلاين؛ الأسعار والتكاليف تقديراتك أنت.

التفاصيل في [docs/README.md](docs/README.md).
