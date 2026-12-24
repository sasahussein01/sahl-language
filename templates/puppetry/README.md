# قالب عرايسي — Sahl Template: puppetry

قالب مسرح عرايس: عرايس قفاز وخيوط وعروض حارة محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-puppetry --template puppetry
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/puppetry.apk
```

ملحوظة تسجيل: القالب ده على القرص بشجرة كاملة من موجة BG،
وتسجيله في سقالة `sahlc.py new` لسه خطوة دمج عند المسؤول
عن ملف السقالة المشترك — أمر `new` اللي فوق بيشتغل بعد
التسجيل، وتشغيل القالب وفحصه وبناؤه من مجلده شغالين دلوقتي.

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/puppet_show.sahl` ومنطق
  وحسابات نقية في `src/services/puppetry.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر تخطيط وحسابات محلي، مش تنفيذ فعلي من التطبيق ولا عرض عرايس فعلي ولا حجز مسرح من التطبيق ولا تصريح عرض رسمي؛ الأرقام تقديراتك أنت
ومفيش أي اتصال خارجي بيحصل من القالب ده.

التفاصيل في [docs/README.md](docs/README.md).
