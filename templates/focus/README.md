# قالب تركيزي — Sahl Template: focus

قالب تركيز: جلسات بومودورو مسجلة، نقاط تركيز، نسبة هدف يومي ورسائل استراحة حسب طول الجلسة.

## البداية السريعة

```bash
# إنشاء مشروع جديد من القالب ده
python3 ../../sahlc.py new my-focus --template focus

# أو تشغيل القالب نفسه بالمفسر وبناء APK
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/focus.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` بواجهة Material 3 هادية
  وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/session.sahl` ومنطق
  وحسابات نقية في `src/services/focus.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده عدّاد جلسات ونقاط، مش مؤقت بيقفل تطبيقات ولا بيمنع إشعارات النظام؛ شغّل مؤقتك وارجع سجل الجلسة.

التفاصيل في [docs/README.md](docs/README.md).
