# ميجا سويت — ملاحظات الوكلاء

- كود التطبيق سهل بس؛ مفيش Java/Kotlin مكتوب يدوياً في `src/`.
- الشاشات في `src/screens/`، المكونات المشتركة في `src/components/`،
  المنطق النقي القابل للاختبار في `src/services/logic.sahl`.
- التصميم هادي: أخضر مريمي مطفي `#24584F`، حواف 26، أيقونات
  Material رسمية، من غير إيموجي في الواجهة.
- قبل التسليم: `python3 sahlc.py all examples/mega-suite -o dist/SahlMega.apk`
