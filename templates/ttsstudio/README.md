# قالب نطقي — Sahl Template: ttsstudio

قالب تخطيط نطق نصوص: كلمات ومقاطع ودقائق وتكلفة محفوظة محلياً.

## البداية السريعة

```bash
python3 ../../sahlc.py new my-ttsstudio --template ttsstudio
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/ttsstudio.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/voice_script.sahl` ومنطق
  وحسابات نقية في `src/services/ttsstudio.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده دفتر تخطيط وحسابات محلي، مش نموذج ذكاء اصطناعي حقيقي ولا توليد صوت فعلي ولا استنساخ صوت ولا نطق من الجهاز هنا؛ الأرقام تقديراتك أنت
ومفيش أي اتصال خارجي بيحصل من القالب ده.

التفاصيل في [docs/README.md](docs/README.md).
