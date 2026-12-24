# قالب مستنداتي — Sahl Template: ragsearch

قالب بحث مستندات: صفحات ومقاطع وفهرس ودقة استرجاع محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-ragsearch --template ragsearch
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/ragsearch.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/document.sahl` ومنطق
  وحسابات نقية في `src/services/ragsearch.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر تخطيط وحسابات محلي، مش نموذج ذكاء اصطناعي حقيقي ولا بحث دلالي فعلي ولا قراءة ملفاتك ولا إجابة من مستندات؛ الأرقام تقديراتك أنت
ومفيش أي اتصال خارجي بيحصل من القالب ده.

التفاصيل في [docs/README.md](docs/README.md).
