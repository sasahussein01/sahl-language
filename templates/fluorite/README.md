# قالب فلوريتي — Sahl Template: fluorite

قالب متابعة بلورات الفلوريت: بلورات فلوريت مكعبة شاحبة وقواعد عرض مربعة وبطاقات أوجه محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-fluorite --template fluorite
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/fluorite.apk
```

ملحوظة تسجيل: القالب ده مسجل في سقالة `sahlc.py new` من
موجة EB، فأمر `new` اللي فوق بيشتغل على طول، وتشغيل
القالب وفحصه وبناؤه من مجلده شغالين كمان.

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/fluorite_crystal.sahl` ومنطق
  وحسابات نقية في `src/services/fluorite.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر تخطيط وحسابات محلي، مش تنفيذ فعلي من التطبيق ولا فحص فلوريت فعلي ولا اختبار توهج فعلي من التطبيق ولا اعتماد بلورات مكعبة معتمد؛ الأرقام تقديراتك أنت
ومفيش أي اتصال خارجي بيحصل من القالب ده.

التفاصيل في [docs/README.md](docs/README.md).
