# قالب طيوري — Sahl Template: birdwatch

قالب رصد طيور: رصدات وأنواع ومواسم وأماكن مشاهدة محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-birdwatch --template birdwatch
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/birdwatch.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/bird_sighting.sahl` ومنطق
  وحسابات نقية في `src/services/birdwatch.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر تخطيط وحسابات محلي، مش لعبة جاهزة للعب ولا تعرف تلقائي على الطيور ولا تسجيل صوت فعلي ولا دليل ميداني رسمي؛ الأرقام تقديراتك أنت
ومفيش أي اتصال خارجي بيحصل من القالب ده.

التفاصيل في [docs/README.md](docs/README.md).
