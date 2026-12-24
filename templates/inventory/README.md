# قالب مخزني — Sahl Template: inventory

قالب مخزون: أصناف بكمية وسعر وقيمة كلية، تنبيه قرب النفاد بحد أدنى، نسبة امتلاء، وكمية طلب للوصول لهدف.

## البداية السريعة

```bash
# إنشاء مشروع جديد من القالب ده
python3 ../../sahlc.py new my-inventory --template inventory

# أو تشغيل القالب نفسه بالمفسر وبناء APK
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/inventory.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` بواجهة Material 3 هادية
  وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/item.sahl` ومنطق
  وحسابات نقية في `src/services/inventory.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

الأصناف أمثلة مدمجة والصرف عدّاد محلي، مش نظام مخازن كامل ولا باركود ولا مزامنة. وسّع النموذج والتخزين لو محتاج جرداً كاملاً.

التفاصيل في [docs/README.md](docs/README.md).
