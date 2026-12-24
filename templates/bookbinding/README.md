# قالب تجليدي — Sahl Template: bookbinding

قالب تجليد كتب: ملازم وكعوب وخياطة وجلد تجليد محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-bookbinding --template bookbinding
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/bookbinding.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/bound_book.sahl` ومنطق
  وحسابات نقية في `src/services/bookbinding.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر متابعة وحسابات محلي، مش مطبعة تجليد حقيقية ولا طلب تجليد ولا ضمان جودة؛ الأرقام تقديراتك أنت.

التفاصيل في [docs/README.md](docs/README.md).
