# المعمارية

- `src/main.sahl`: نقطة الدخول الوحيدة (كتلة تطبيق + صفحات + شريط تنقل).
- `src/state.sahl`: حالة عامة. `src/themes/`: السمة والألوان.
- `src/features/<slug>/`: كل ميزة معزولة (screen/component/service/model).
- `src/screens/`: الرئيسية والإعدادات وصفحات إضافية.
- `src/components/` مكونات مشتركة، `src/services/` حفظ/API/تحليلات،
  `src/models/` نماذج، `src/utils/` أدوات نقية.
- `tests/test_<slug>.sahl`: اختبار خدمة ونموذج كل ميزة بالمفسر.
الملفات المستوردة مفيهاش كتلة تطبيق؛ دوال وأصناف ومتغيرات بس.
