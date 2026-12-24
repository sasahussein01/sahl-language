# قالب زراعتي — Sahl Template: farming

قالب زراعة: مياه ري وبذور صفوف وإنتاج متوقع وعد تنازلي لحصاد محفوظ محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-farming --template farming
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/farming.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/crop.sahl` ومنطق
  وحسابات نقية في `src/services/farming.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر متابعة زراعة محلي، مش إرشاد زراعي رسمي ولا توقع محصول مضمون؛ أي قرار ري أو تسميد يتراجع مع مهندس زراعي.

التفاصيل في [docs/README.md](docs/README.md).
