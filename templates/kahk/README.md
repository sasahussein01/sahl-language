# قالب كحكي — Sahl Template: kahk

قالب كحك العيد: دقيق وسمنة وحشو وسكر بودرة محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-kahk --template kahk
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/kahk.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/kahk_tray.sahl` ومنطق
  وحسابات نقية في `src/services/kahk.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر متابعة وحسابات محلي، مش محل حلويات عيد حقيقي ولا طلب كحك ولا ضمان طعم؛ الأرقام تقديراتك أنت.

التفاصيل في [docs/README.md](docs/README.md).
