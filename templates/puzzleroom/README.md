# قالب غرفتي — Sahl Template: puzzleroom

قالب غرف ألغاز: غرف وأقفال وتلميحات وأزمنة خروج محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-puzzleroom --template puzzleroom
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/puzzleroom.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/puzzle_room.sahl` ومنطق
  وحسابات نقية في `src/services/puzzleroom.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر تخطيط وحسابات محلي، مش لعبة جاهزة للعب ولا غرفة هروب حقيقية ولا حجز مواعيد ولا حلول ألغاز جاهزة؛ الأرقام تقديراتك أنت
ومفيش أي اتصال خارجي بيحصل من القالب ده.

التفاصيل في [docs/README.md](docs/README.md).
