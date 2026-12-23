# دليل وكلاء المعرض الغني

- كود التطبيق كله سهل في `src/` (شاشات/مكونات/خدمات/نماذج/سمات)،
  ممنوع Java/Kotlin يدوي. `tools/generate_assets.py` أداة توليد
  أصول بس، مش كود تطبيق.
- التصميم هادي: `calm-light`/`calm-dark`، مريمي ورملي، أيقونات
  Material رسمية وأيقونات PNG مرسومة، ممنوع إيموجي في الواجهة.
- قبل التسليم: `python3 sahlc.py all examples/rich-showcase -o dist/SahlRich.apk`
  (بعد `deps --fetch` مرة واحدة عشان تبعية Lottie).
- متزودش أصول حشو عشان الحجم؛ أي صورة أو خط جديد لازم يتعرض فعلاً.
