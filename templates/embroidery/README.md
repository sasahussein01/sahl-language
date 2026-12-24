# قالب تطريزي — Sahl Template: embroidery

قالب تطريز: خيط وغرز وقماش وبكرات ألوان محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-embroidery --template embroidery
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/embroidery.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/embroidery_piece.sahl` ومنطق
  وحسابات نقية في `src/services/embroidery.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر متابعة وحسابات محلي، مش مشغل تطريز حقيقي ولا طلب شغل ولا بيع قماش؛ الأرقام تقديراتك أنت.

التفاصيل في [docs/README.md](docs/README.md).
