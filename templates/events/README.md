# قالب مناسباتي — Sahl Template: events

قالب مناسبات: عد تنازلي وميزانية ضيوف ومهام تجهيز محفوظة محلياً.

## البداية السريعة

```bash
# إنشاء مشروع جديد من القالب ده
python3 ../../sahlc.py new my-events --template events

# أو تشغيل القالب نفسه بالمفسر وبناء APK
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/events.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/event.sahl` ومنطق
  وحسابات نقية في `src/services/events.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر مناسبات وميزانية ضيوف محلي، مش حجز قاعات ولا دفع حقيقي ولا دعوات رسمية؛ أكد أي حجز مع المكان نفسه.

التفاصيل في [docs/README.md](docs/README.md).
