# قالب ماجنيتيتي — Sahl Template: magnetite

قالب متابعة حبات الماجنيتيت: حبات ماجنيتيت سوداء ثقيلة وصواني عرض معدنية وبطاقات فرز محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-magnetite --template magnetite
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/magnetite.apk
```

ملحوظة تسجيل: القالب ده مسجل في سقالة `sahlc.py new` من
موجة EH، فأمر `new` اللي فوق بيشتغل على طول، وتشغيل
القالب وفحصه وبناؤه من مجلده شغالين كمان.

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/magnetite_grain.sahl` ومنطق
  وحسابات نقية في `src/services/magnetite.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر تخطيط وحسابات محلي، مش تنفيذ فعلي من التطبيق ولا فحص ماجنيتيت فعلي ولا قياس جذب مغناطيسي فعلي من التطبيق ولا اعتماد خامات مغناطيسية معتمد؛ الأرقام تقديراتك أنت
ومفيش أي اتصال خارجي بيحصل من القالب ده.

التفاصيل في [docs/README.md](docs/README.md).
