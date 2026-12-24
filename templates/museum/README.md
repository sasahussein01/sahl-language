# قالب متحفي — Sahl Template: museum

قالب متحف: تذاكر وخصم مجموعة وجولات يوم وسعة قاعة محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-museum --template museum
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/museum.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/exhibit.sahl` ومنطق
  وحسابات نقية في `src/services/museum.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده مخطط زيارة وحسابات محلي، مش حجز تذكرة رسمي ولا أسعار متحف حقيقي؛ راجع المكان نفسه قبل ما تروح.

التفاصيل في [docs/README.md](docs/README.md).
