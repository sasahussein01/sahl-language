# قالب تطوعي — Sahl Template: volunteering

قالب تطوع: فرص وساعات ونقاط أثر وهدف شهري محفوظ محلياً.

## البداية السريعة

```bash
# إنشاء مشروع جديد من القالب ده
python3 ../../sahlc.py new my-volunteering --template volunteering

# أو تشغيل القالب نفسه بالمفسر وبناء APK
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/volunteering.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/opportunity.sahl` ومنطق
  وحسابات نقية في `src/services/volunteering.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر ساعات وفرص تطوع محلي، مش جمعية خيرية ولا تحويل تبرعات حقيقي ولا توثيق رسمي لساعاتك؛ اتأكد من أي جهة قبل ما تتطوع أو تتبرع.

التفاصيل في [docs/README.md](docs/README.md).
