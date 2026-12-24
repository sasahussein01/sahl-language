# قالب وسائطي — Sahl Template: media

قالب وسائط: رسوم بيانية وكاميرا واختيار ملفات وخريطة، ودفتر عناصر وسائط محفوظ محلياً.

## البداية السريعة

```bash
# إنشاء مشروع جديد من القالب ده
python3 ../../sahlc.py new my-media --template media

# أو تشغيل القالب نفسه بالمفسر وبناء APK
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/media.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/media_item.sahl` ومنطق
  وحسابات نقية في `src/services/media.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر وسائط ورسوم من مكونات سهل، مش مشغل احترافي ولا معرض صور حقيقي؛ اربط Media3 وكاميرا احترافية لو محتاج تشغيل وتحرير متقدم.

التفاصيل في [docs/README.md](docs/README.md).
