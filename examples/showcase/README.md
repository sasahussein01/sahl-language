# معرض سهل — Showcase

إثبات عملي لمزايا واجهة سهل 1.0:

- **حالة إعلانية**: `عداد_حالة` + `منطقة_تفاعلية` — تغيير الحالة بيعيد
  بناء المنطقة المعتمدة عليها بس (`src/components/counter.sahl`).
- **قائمة معاد تدويرها**: `قائمة_معاد_تدويرها` بـ200 عنصر، هيكل الصف
  بيُعاد استخدامه (ListView adapter) (`src/screens/list.sahl`).
- **تنقل بمكدس رجوع**: `ارجع` / `ارجع_لـ` / زر رجوع الجهاز، من غير
  تكرار صفحات في المكدس.
- **ألوان نظام ديناميكية**: سمة `ديناميكي` (Material You، Android 12+)
  ووضع ليلي بيتحفظ (`بدل_الوضع_الليلي`).

```bash
python3 sahlc.py check examples/showcase
python3 sahlc.py build examples/showcase -o Showcase.apk
SAHL_KEYSTORE_PASSWORD=... python3 sahlc.py release examples/showcase \
    -o Showcase-release.apk --aab
```
