# قالب سمائي — Sahl Template: astronomy

قالب فلك: طور قمر تقريبي ودفتر رصد ونقاط وهدف ليالي رصد محفوظ محلياً.

## البداية السريعة

```bash
# إنشاء مشروع جديد من القالب ده
python3 ../../sahlc.py new my-astronomy --template astronomy

# أو تشغيل القالب نفسه بالمفسر وبناء APK
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/astronomy.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/observation.sahl` ومنطق
  وحسابات نقية في `src/services/astronomy.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-dark` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

حساب طور القمر هنا تقريبي للتعلم والرصد الهاوي، مش تقويم فلكي دقيق ولا تلسكوب ولا تنبؤ طقس؛ المواعيد الدقيقة من مصدر فلكي رسمي.

التفاصيل في [docs/README.md](docs/README.md).
