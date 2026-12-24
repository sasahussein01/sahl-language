# قالب سينمتي — Sahl Template: cinema

قالب سينما: تذاكر وقائمة أفلام ونقاط مشاهدة محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-cinema --template cinema
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/cinema.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/movie.sahl` ومنطق
  وحسابات نقية في `src/services/cinema.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر أفلام وتذاكر محلي، مش حجز سينما ولا بث أفلام ولا شراء تذاكر حقيقي؛ أكد أي حجز مع السينما نفسها.

التفاصيل في [docs/README.md](docs/README.md).
