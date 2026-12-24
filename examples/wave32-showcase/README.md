# wave32-showcase — مصمم متعدد الصفحات + سجل موقّع

تطبيق برهان موجة 32، مكتوب بسهل بس وشجرة كاملة:

- `design/design.json` — تصميم 3 صفحات (الرئيسية/الحزم
  الموقعة/إعدادات) بأيقونات تنقل لكل صفحة.
- `src/main.sahl` — اتولد من التصميم نفسه:
  `python3 sahlc.py designer --from-json design/design.json -o src/main.sahl`
- `design/designer.html` — المصمم البصري المستقل بتبويبات
  صفحات (إضافة/نسخ/حذف/تسمية/أيقونة) وتصدير سهل/JSON.
- `registry-demo/` — فهرس سجل موقّع Ed25519 وحزمة
  `sahl-utils` ومفتاح الناشر العام (الخاص اتولد للتوقيع
  واتحذف؛ ده مفتاح تجريبي مش مفتاح نشر حقيقي).

## تحقق وبناء

```bash
python3 sahlc.py designer --validate design/design.json --json
python3 sahlc.py registry verify --index registry-demo/registry.json \
  --trusted-key registry-demo/publisher-public-key.json --require-signed
python3 sahlc.py all . -o app.apk
```

برهان بناء وتدقيق، مش تشغيل هاتف (A72 غير متحقق للموجة دي).
