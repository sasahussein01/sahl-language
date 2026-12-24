# قالب لعبة النقاط — Sahl Template: game

قالب لعبة نقاط: جولات وأهداف ومستويات وأعلى نقاط محفوظة محلياً، وواجهة هادية داكنة.

## البداية السريعة

```bash
# إنشاء مشروع جديد من القالب ده
python3 ../../sahlc.py new my-game --template game

# أو تشغيل القالب نفسه بالمفسر وبناء APK
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/game.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/round.sahl` ومنطق
  وحسابات نقية في `src/services/game.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-dark` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

دي لعبة نقاط 2D بسيطة بأزرار وبطاقات، مش محرك ألعاب ثلاثي ولا فيزياء كاملة؛ لوحة اللعبة والمشهد والجسيمات موجودة في اللغة لو عايز توسعها.

التفاصيل في [docs/README.md](docs/README.md).
