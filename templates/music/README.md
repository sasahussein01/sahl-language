# قالب موسيقاي — Sahl Template: music

قالب موسيقى: قائمة تشغيل بأغاني ومدد منسقة، عداد مرات تشغيل ومفضلة محفوظة، وإضافة أغنية جديدة محلياً.

## البداية السريعة

```bash
# إنشاء مشروع جديد من القالب ده
python3 ../../sahlc.py new my-music --template music

# أو تشغيل القالب نفسه بالمفسر وبناء APK
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/music.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية والمفضلة وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/track.sahl` ومنطق
  وحسابات نقية في `src/services/playlist.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-dark` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

الأغاني عينة محلية والتشغيل هنا عدّاد وتنبيه، مش مشغل صوت فعلي. اربط ملفات صوت أو خدمة بث مرخصة قبل النشر، واحترم حقوق الأغاني.

التفاصيل في [docs/README.md](docs/README.md).
