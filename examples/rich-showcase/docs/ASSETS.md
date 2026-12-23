# مصدر الأصول وتراخيصها

| الأصل | المصدر | الترخيص |
|---|---|---|
| `assets/fonts/plex.ttf` + `plex-semibold.ttf` | IBM Plex Sans Arabic، منسوخ من `examples/ai-chat/assets/fonts/` | SIL Open Font License 1.1 — النص الكامل في `assets/fonts/OFL.txt`؛ التضمين في تطبيق مسموح صراحة |
| `assets/images/*.jpg` (8 صور) | رسم برمجي أصلي بـPillow من `tools/generate_assets.py` | أصل المشروع نفسه، لا صور خارجية |
| `assets/icons/*.png` (7 أيقونات) | رسم برمجي أصلي من نفس الأداة | أصل المشروع نفسه |
| `assets/lottie/success.json` | حركة بسيطة مكتوبة للمشروع (دائرة وعلامة صح) | أصل المشروع نفسه |
| مكتبة Lottie 6.5.2 | `com.airbnb.android:lottie` من Maven Central + تبعيات AndroidX من Google Maven | Apache-2.0، البصمات مقفولة في `sahl.lock.json` |
| أيقونات الأزرار والتنقل | Material Symbols الرسمية من Google، مدمجة في runtime سهل | Apache-2.0 |

إعادة توليد الصور والأيقونات:

```bash
python3 examples/rich-showcase/tools/generate_assets.py
```

مفيش أي حشو حجم: كل بايت زيادة جاي من خط أو صورة معروضة فعلاً
أو مكتبة مربوطة وبتشتغل (`متحرك "success"`).
