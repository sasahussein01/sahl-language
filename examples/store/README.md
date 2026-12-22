# متجر سهل — مثال إثبات

متجر كامل مكتوب بلغة سهل بس: شبكة منتجات (شبكة 2)، بحث، شرائح فئات،
بطاقات منتج بمكوّن قابل لإعادة الاستخدام، سلة محفوظة على الجهاز،
حوار إتمام شراء، تأكيد إفراغ، مشاركة، إشعار، وإعدادات بمفاتيح
(داكن/فاتح واهتزاز). شجرة كاملة: src/screens/components/services/
models/themes + assets + tests + docs + config + design + sahl.json.

بناء: `python3 ../../sahlc.py all . -o ../../dist/SahlStore.apk`
اختبار: `python3 ../../sahlc.py run tests/smoke.sahl`
