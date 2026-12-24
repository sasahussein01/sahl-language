# قالب سودوكوي — Sahl Template: sudokuclub

قالب سودوكو: شبكات ومستويات وأزمنة حل وأخطاء محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-sudokuclub --template sudokuclub
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/sudokuclub.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/sudoku_grid.sahl` ومنطق
  وحسابات نقية في `src/services/sudokuclub.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر تخطيط وحسابات محلي، مش لعبة جاهزة للعب ولا مولد شبكات فعلي ولا حل تلقائي للألغاز ولا ترتيب عالمي؛ الأرقام تقديراتك أنت
ومفيش أي اتصال خارجي بيحصل من القالب ده.

التفاصيل في [docs/README.md](docs/README.md).
