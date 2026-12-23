# سهل 1.3 — تصميم غني وأدوات وكلاء

## ليه التطبيقات كانت صغيرة؟
حجم APK بيتبع المحتوى: كود سهل من غير صور/خطوط/مكتبات بيطلع
200-300KB، وده مش عيب ولا حشو. لما تضيف صور وخطوط ومكتبة
حقيقية الحجم بيكبر طبيعياً لميجابايت. مثال `examples/rich-showcase`:
APK ‏4.7MB = dex ‏2.76MB (Runtime+Lottie+AndroidX) + صور 1.26MB +
خطوط 207KB + موارد. من غير Lottie كان هيبقى ~1.9MB بالأصول بس.
ممنوع تكبير الحجم بحشو فاضي.

## زجاج سائل وتصميم مخصص
```sahl
زجاج_سائل({"شفافية": 0.55, "ضبابية": 18, "حواف": 28, "لمعة": 0.35}) {
    عنوان "بطاقة زجاجية"
}
زر_زجاجي("ابدأ", "play_arrow", دالة() { اطبع "تمام" })
خلفية_متدرجة(["#256B57", "#4E8A74"], "قطري")
```
ضبابية الخلفية الحقيقية API 31+ بس (RenderEffect على لقطة الخلفية)؛
تحتها زجاج شفاف بحدود متدرجة ولمعة وظل من غير ادعاء blur.
`يدعم_ضبابية_زجاج()` بيقول الحقيقة.

## حزم خطوط
```sahl
حزمة_خط("هادي", {"عادي": "fonts/plex.ttf",
  "عنوان": {"ملف": "fonts/plex-semibold.ttf", "حجم": 20}})
طبق_خط(عنصر, "عنوان")
```
الملفات من `assets/fonts`، والملف الناقص له بديل آمن وبيتبلّغ.

## بطاقة ويب ومكتبات
```sahl
متغير ب = بطاقة_ويب("https://example.com", {"ارتفاع": 300, "داكن": "تلقائي"})
```
بطاقة WebView مدورة بشريط هادي وتقدم وحالة خطأ/أوفلاين وجسر
JavaScript آمن اختياري (https + نطاقات محددة بس).
إعدادات مكتبات جاهزة: `python3 sahlc.py deps --presets` ثم
`deps <project> --preset lottie|media3|camerax|room` (بيعدل
sahl.json بس؛ التنزيل بـ`--fetch` صراحة عشان الحصة).

## أدوات الوكيل
```bash
python3 sahlc.py agent plan myapp --preset huge --json
python3 sahlc.py agent scaffold myapp --preset commerce --json
python3 sahlc.py agent verify myapp --json
python3 sahlc.py agent pipeline myapp -o app.apk --screenshot build/screen.png --json
python3 sahlc.py agent tools --json
```
التفاصيل: `docs/agent-pipeline.md`. اللقطة عبر adb من التطبيق
المفتوح فعلياً، والفشل مصنّف في JSON من غير صورة وهمية.

## إصلاح مهم
دمج مانيفست المكتبات بقى يدمج `meta-data` جوه نفس الـprovider
بدل حذفها — حذف `ProcessLifecycleInitializer` كان بيوقع
تطبيقات AndroidX/Lottie عند الفتح.
