# المعرض الغني — Rich Showcase

معرض بصري كامل مكتوب **بلغة سهل بس** (من غير Java/Kotlin في كود
التطبيق)، بيُثبت إن سهل تقدر تعمل تطبيق غني بصرياً بحجم طبيعي
أكبر من 1MB من أصول ومكتبة حقيقية — من غير أي حشو:

- **خمس صفحات**: الرئيسية، المعرض، الويب (WebView كامل)،
  البروفايل، الإعدادات — بتنقل سفلي ومكدس رجوع.
- **صورة رئيسية** `assets/images/hero.jpg` (1600×1000) وست صور
  معرض وغلاف بروفايل، كلها مرسومة برمجياً بـ
  `tools/generate_assets.py` (Pillow): طبقات وتدرجات وتفاصيل،
  لا صور خارجية.
- **بطاقات زجاجية ومتدرجة**: `زجاجية { }` و`متدرجة { }` من محرك
  تصميم سهل، فوق لوحة هادية مريمية/رملية.
- **خط عربي حقيقي**: IBM Plex Sans Arabic
  (`assets/fonts/plex.ttf` + `plex-semibold.ttf` للعناوين)
  بترخيص SIL OFL-1.1 — نص الترخيص في `assets/fonts/OFL.txt`.
- **أيقونات PNG مرسومة**: نجمة وورقة وموجة وشمس وجبل وبوصلة
  (`ايقونة_ملف`)، غير أيقونات Material الرسمية في الأزرار
  والتنقل. ممنوع إيموجي في الواجهة.
- **حركة Lottie رسمية**: تبعية `com.airbnb.android:lottie:6.5.2`
  معلنة في `sahl.json` ومربوطة فعلاً في الـAPK، والحركة من
  `assets/lottie/success.json` المحلي عبر `متحرك "success"`.
- **حالة تفاعلية**: عدّاد مفضلة إعلاني بيتحفظ على الجهاز،
  رسم بياني أعمدة، شريط تقدم، بحث وشرائح، مجموعات إعدادات
  بمفاتيح حقيقية ومظهر فاتح/داكن/ألوان نظام محفوظ.

## البناء

```bash
# مرة واحدة: تنزيل تبعية Lottie وقفل بصماتها (بيستخدم شبكة)
python3 sahlc.py deps examples/rich-showcase --fetch
# فحص + بناء
python3 sahlc.py doctor examples/rich-showcase
python3 sahlc.py check examples/rich-showcase
python3 sahlc.py test examples/rich-showcase
python3 sahlc.py build examples/rich-showcase -o dist/SahlRich.apk
```

الحجم أكبر من التطبيقات الخفيفة (حوالي 220KB) لأن فيه خطين
وصوراً حقيقية ومكتبة Lottie بتبعياتها — دي تكلفة الغنى البصري
نفسها، معلنة قبل التنزيل. التفاصيل وتوزيع الحجم في
`docs/README.md` ومصدر الأصول وتراخيصها في `docs/ASSETS.md`.
