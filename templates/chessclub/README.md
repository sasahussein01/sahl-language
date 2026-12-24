# قالب شطرنجي — Sahl Template: chessclub

قالب نادي شطرنج: مباريات ونقلات وتصنيف وتدريب افتتاحيات محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-chessclub --template chessclub
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/chessclub.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/chess_match.sahl` ومنطق
  وحسابات نقية في `src/services/chessclub.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر تخطيط وحسابات محلي، مش لعبة جاهزة للعب ولا خصم شطرنج فعلي ولا تصنيف رسمي معتمد ولا مباريات شبكية؛ الأرقام تقديراتك أنت
ومفيش أي اتصال خارجي بيحصل من القالب ده.

التفاصيل في [docs/README.md](docs/README.md).
