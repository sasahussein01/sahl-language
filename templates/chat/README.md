# قالب محادثاتي — Sahl Template: chat

قالب محادثة: شاشة شات كاملة باقتراحات وردود محلية، قائمة محادثات وبحث، وعداد رسائل محفوظ على الجهاز.

## البداية السريعة

```bash
# إنشاء مشروع جديد من القالب ده
python3 ../../sahlc.py new my-chat --template chat

# أو تشغيل القالب نفسه بالمفسر وبناء APK
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/chat.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية والمحادثات وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/message.sahl` ومنطق
  وحسابات نقية في `src/services/replies.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

الردود محلية بقواعد بسيطة على الجهاز، مش ذكاء اصطناعي ومش مراسلة حقيقية بين أجهزة. اربط خدمة مراسلة أو نموذج حقيقي قبل النشر، ومتخزنش محادثات حساسة من غير تشفير.

التفاصيل في [docs/README.md](docs/README.md).
