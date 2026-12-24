# قالب ناياتي — Sahl Template: naymaking

قالب صناعة ناي: غاب وثقوب وضبط صوت وأفواه محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-naymaking --template naymaking
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/naymaking.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/nay_flute.sahl` ومنطق
  وحسابات نقية في `src/services/naymaking.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر متابعة وحسابات محلي، مش ورشة ناي حقيقية ولا بيع ناي ولا ضمان ضبط مقام؛ الأرقام تقديراتك أنت.

التفاصيل في [docs/README.md](docs/README.md).
