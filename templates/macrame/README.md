# قالب مكرميتي — Sahl Template: macrame

قالب مكرمية: حبال وعقد وعلاقات حائط محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-macrame --template macrame
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/macrame.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/macrame_piece.sahl` ومنطق
  وحسابات نقية في `src/services/macrame.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر متابعة وحسابات محلي، مش ورشة مكرمية حقيقية ولا طلب علاقة ولا ضمان ثبات عقد؛ الأرقام تقديراتك أنت.

التفاصيل في [docs/README.md](docs/README.md).
