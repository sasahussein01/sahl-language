# قالب بريريتي — Sahl Template: prairie

قالب متابعة البراري العشبية الواسعة: رقع براري عشبية واسعة وأزهار برية موسمية وخطوط ملقحات محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-prairie --template prairie
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/prairie.apk
```

ملحوظة تسجيل: القالب ده مسجل في سقالة `sahlc.py new` من
موجة DN، فأمر `new` اللي فوق بيشتغل على طول، وتشغيل
القالب وفحصه وبناؤه من مجلده شغالين كمان.

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/prairie_patch.sahl` ومنطق
  وحسابات نقية في `src/services/prairie.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر تخطيط وحسابات محلي، مش تنفيذ فعلي من التطبيق ولا زراعة براري فعلية ولا حرق موصوف فعلي من التطبيق ولا اعتماد بيئي معتمد؛ الأرقام تقديراتك أنت
ومفيش أي اتصال خارجي بيحصل من القالب ده.

التفاصيل في [docs/README.md](docs/README.md).
