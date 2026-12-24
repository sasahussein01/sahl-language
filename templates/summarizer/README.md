# قالب ملخصي — Sahl Template: summarizer

قالب تلخيص مستندات: كلمات وهدف ووقت قراءة وتوفير محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-summarizer --template summarizer
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/summarizer.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/summary_note.sahl` ومنطق
  وحسابات نقية في `src/services/summarizer.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر تخطيط وحسابات محلي، مش نموذج ذكاء اصطناعي حقيقي ولا تلخيص تلقائي فعلي ولا فهم لمستنداتك ولا ضمان دقة ملخص؛ الأرقام تقديراتك أنت
ومفيش أي اتصال خارجي بيحصل من القالب ده.

التفاصيل في [docs/README.md](docs/README.md).
