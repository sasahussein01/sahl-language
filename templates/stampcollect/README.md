# قالب طوابعي — Sahl Template: stampcollect

قالب جمع طوابع: طوابع وإصدارات وبلدان وحالات حفظ محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-stampcollect --template stampcollect
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/stampcollect.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/stamp_piece.sahl` ومنطق
  وحسابات نقية في `src/services/stampcollect.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر تخطيط وحسابات محلي، مش لعبة جاهزة للعب ولا تقييم رسمي للطوابع ولا بيع وشراء فعلي ولا كشف طوابع مزورة؛ الأرقام تقديراتك أنت
ومفيش أي اتصال خارجي بيحصل من القالب ده.

التفاصيل في [docs/README.md](docs/README.md).
