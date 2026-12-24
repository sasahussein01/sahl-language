# قالب متصفحي — Sahl Template: browser

قالب متصفح: WebView حقيقي وتبويبات ومفضلة وسجل وتنزيلات ومتخفي، وعلامات محفوظة محلياً.

## البداية السريعة

```bash
# إنشاء مشروع جديد من القالب ده
python3 ../../sahlc.py new my-browser --template browser

# أو تشغيل القالب نفسه بالمفسر وبناء APK
python3 ../../sahlc.py run .
python3 ../../sahlc.py check .
python3 ../../sahlc.py build . -o build/browser.apk
```

## إيه جوه القالب؟

- شاشات كاملة في `src/screens/` (رئيسية وتقدم وإعدادات)
  بواجهة Material 3 هادية وأيقونات Material رسمية، من غير إيموجي.
- نموذج بيانات كصنف في `src/models/bookmark.sahl` ومنطق
  وحسابات نقية في `src/services/browser.sahl` وتخزين
  محلي في `src/services/storage.sahl`.
- مكونات قابلة لإعادة الاستخدام في `src/components/` وثيم
  `calm-light` في `src/themes/theme.sahl` وتوكنز في `design/`.
- اختبارات منطق في `tests/test_main.sahl` ودخان في `tests/smoke.sahl`.

## حدود صريحة

ده WebView أندرويد، مش متصفح Gecko ولا إضافات فايرفوكس؛ إضافات سهل سكربتات محتوى بتتحقن في الصفحات، والتخفي مش عزل كوكيز كامل. GeckoView خيار مربوط أتقل بكتير لو محتاج إضافات حقيقية.

التفاصيل في [docs/README.md](docs/README.md).
