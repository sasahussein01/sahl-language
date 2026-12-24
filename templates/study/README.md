# قالب مذاكرتي — Sahl Template: study

قالب مذاكرة: جلسات تركيز وبطاقات مراجعة ونقاط وهدف أسبوعي محفوظ محلياً.

## البداية السريعة

```bash
# إنشاء مشروع جديد من القالب ده
python3 ../../sahlc.py new my-study --template study

# أو تشغيل القالب نفسه بالمفسر وبناء APK
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/study.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/session.sahl` ومنطق
  وحسابات نقية في `src/services/study.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر جلسات وبطاقات مراجعة محلي، مش بديل مدرس ولا منهج رسمي ولا بيصحح واجبك؛ راجع منهجك مع مدرسك.

التفاصيل في [docs/README.md](docs/README.md).
