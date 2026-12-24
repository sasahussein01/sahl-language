# قالب كودي_الذكي — Sahl Template: codeassistant

قالب مساعد كود: ملفات ومقترحات وقبول وتوثيق محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-codeassistant --template codeassistant
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/codeassistant.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/code_review.sahl` ومنطق
  وحسابات نقية في `src/services/codeassistant.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر تخطيط وحسابات محلي، مش نموذج ذكاء اصطناعي حقيقي ولا كتابة كود تلقائية فعلية ولا تشغيل مشروعك ولا إصلاح أخطاء حقيقي؛ الأرقام تقديراتك أنت
ومفيش أي اتصال خارجي بيحصل من القالب ده.

التفاصيل في [docs/README.md](docs/README.md).
