# قالب مقياسي — Sahl Template: nilometer

قالب مقياس النيل: قراءات منسوب ودرجات عمود ومواسم فيضان محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-nilometer --template nilometer
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/nilometer.apk
```

ملحوظة تسجيل: القالب ده على القرص بشجرة كاملة من موجة BG،
وتسجيله في سقالة `sahlc.py new` لسه خطوة دمج عند المسؤول
عن ملف السقالة المشترك — أمر `new` اللي فوق بيشتغل بعد
التسجيل، وتشغيل القالب وفحصه وبناؤه من مجلده شغالين دلوقتي.

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/nile_reading.sahl` ومنطق
  وحسابات نقية في `src/services/nilometer.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر تخطيط وحسابات محلي، مش تنفيذ فعلي من التطبيق ولا قياس منسوب رسمي ولا إعلان فيضان من التطبيق ولا اعتماد ري معتمد؛ الأرقام تقديراتك أنت
ومفيش أي اتصال خارجي بيحصل من القالب ده.

التفاصيل في [docs/README.md](docs/README.md).
