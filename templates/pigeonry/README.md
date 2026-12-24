# قالب حمامي — Sahl Template: pigeonry

قالب تربية حمام: أبراج وأزواج وعلف وسباقات محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-pigeonry --template pigeonry
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/pigeonry.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/pigeon_pair.sahl` ومنطق
  وحسابات نقية في `src/services/pigeonry.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر متابعة وحسابات محلي، مش برج حمام حقيقي ولا بيع حمام ولا ضمان سباق؛ الأرقام تقديراتك أنت.

التفاصيل في [docs/README.md](docs/README.md).
