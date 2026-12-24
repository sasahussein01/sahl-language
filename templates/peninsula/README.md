# قالب شبه جزيرتي — Sahl Template: peninsula

قالب متابعة شبه الجزر الساحلية: شبه جزر ساحلية ممتدة وخلجان جانبية هادية وخطوط ساحل محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-peninsula --template peninsula
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/peninsula.apk
```

ملحوظة تسجيل: القالب ده مسجل في سقالة `sahlc.py new` من
موجة DR، فأمر `new` اللي فوق بيشتغل على طول، وتشغيل
القالب وفحصه وبناؤه من مجلده شغالين كمان.

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/peninsula_coast.sahl` ومنطق
  وحسابات نقية في `src/services/peninsula.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر تخطيط وحسابات محلي، مش تنفيذ فعلي من التطبيق ولا إبحار حول شبه جزيرة فعلي ولا رسم حدود ساحلية فعلي من التطبيق ولا اعتماد مساحي معتمد؛ الأرقام تقديراتك أنت
ومفيش أي اتصال خارجي بيحصل من القالب ده.

التفاصيل في [docs/README.md](docs/README.md).
