# قالب لقطتي — Sahl Template: photostudio

قالب استوديو تصوير: جلسات وإضاءة واختيار صور وحساب محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-photostudio --template photostudio
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/photostudio.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/photo_session.sahl` ومنطق
  وحسابات نقية في `src/services/photostudio.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر تخطيط وحسابات محلي، مش تنفيذ فعلي من التطبيق ولا تصوير فعلي بالكاميرا ولا حجز جلسة من التطبيق ولا طباعة صور معتمدة؛ الأرقام تقديراتك أنت
ومفيش أي اتصال خارجي بيحصل من القالب ده.

التفاصيل في [docs/README.md](docs/README.md).
