# قالب سمسميتي — Sahl Template: simsimiyya

قالب متابعة السمسميات الساحلية: سمسميات سمسمية وترية ساحلية وحوامل عرض منسوجة وبطاقات أوتار محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-simsimiyya --template simsimiyya
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/simsimiyya.apk
```

ملحوظة تسجيل: القالب ده مسجل في سقالة `sahlc.py new` من
موجة EK، فأمر `new` اللي فوق بيشتغل على طول، وتشغيل
القالب وفحصه وبناؤه من مجلده شغالين كمان.

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/simsimiyya_frame.sahl` ومنطق
  وحسابات نقية في `src/services/simsimiyya.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر تخطيط وحسابات محلي، مش تنفيذ فعلي من التطبيق ولا ضبط سمسمية فعلي ولا قياس رنين إطار فعلي من التطبيق ولا اعتماد صناعة سمسميات معتمد؛ الأرقام تقديراتك أنت
ومفيش أي اتصال خارجي بيحصل من القالب ده.

التفاصيل في [docs/README.md](docs/README.md).
