# قالب بنكي — Sahl Template: bank

قالب بنك تجريبي: رصيد محفوظ محلياً، إيداع وتحويل بتحقق من المبلغ والرسوم، سجل حركات، وحاسبة ادخار.

## البداية السريعة

```bash
# إنشاء مشروع جديد من القالب ده
python3 ../../sahlc.py new my-bank --template bank

# أو تشغيل القالب نفسه بالمفسر وبناء APK
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/bank.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية والحركات وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/account.sahl` ومنطق
  وحسابات نقية في `src/services/banking.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده حساب تجريبي محلي بالكامل، مش بنك حقيقي ومفيش فلوس فعلية بتتحرك. أي نشر حقيقي محتاج ترخيص وبنية بنكية ومراجعة أمنية، ومتطلبش بيانات بطاقات من المستخدمين في قالب زي ده.

التفاصيل في [docs/README.md](docs/README.md).
