# قالب خزفي — Sahl Template: ceramics

قالب خزف: طين وطلاء زجاجي ودقائق فرن ورفوف حرق محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-ceramics --template ceramics
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/ceramics.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/ceramic_piece.sahl` ومنطق
  وحسابات نقية في `src/services/ceramics.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر متابعة وحسابات محلي، مش ورشة خزف حقيقية ولا حجز فرن ولا ضمان عدم الكسر؛ الأرقام تقديراتك أنت.

التفاصيل في [docs/README.md](docs/README.md).
